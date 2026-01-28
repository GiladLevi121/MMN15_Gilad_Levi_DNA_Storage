from __future__ import annotations

from dataclasses import dataclass
from random import Random, shuffle
from typing import List, Sequence

from src.encoder.bit_word_map import BITS_TO_WORD
from src.encoder.config import EncoderConfig
from src.encoder.droplet_builder import BuiltDroplet, bits_to_dna6


@dataclass(frozen=True)
class BarcodedOligo:
    """A single oligo with an added AGCT-only barcode."""

    barcode_bits: str     # binary (multiple of 5)
    barcode_dna: str      # A/C/G/T only (no M/R)
    seed_dna: str         # extracted from the droplet (DNA6, but seed part is A/C/G/T only in your case)
    droplet_dna6: str     # original droplet DNA6 (seed+payload DNA6)
    full_oligo_dna6: str  # barcode + seed + droplet_dna6  (as requested)


def _get_valid_5bit_chunks_agct_only() -> list[str]:
    """Return 5-bit chunks that map to 2-letter words containing only A/C/G/T."""
    agct = EncoderConfig.AGCT  # {'A','C','G','T'}
    valid: list[str] = []
    for bits5, word2 in BITS_TO_WORD.items():
        if all(ch in agct for ch in word2):
            valid.append(bits5)

    valid.sort()
    if not valid:
        raise RuntimeError("No AGCT-only chunks exist in BITS_TO_WORD.")
    return valid


def _min_chunks_for_count(count: int, base: int) -> int:
    """Minimal n such that base^n >= count, with n>=1."""
    if count <= 0:
        return 1
    n = 1
    cap = base
    while cap < count:
        n += 1
        cap *= base
    return n


def _index_to_barcode_bits(index: int, valid_chunks: list[str], n_chunks: int) -> str:
    """Encode index in base-V, produce n_chunks of 5-bit chunks (AGCT-only)."""
    if index < 0:
        raise ValueError("index must be non-negative")

    V = len(valid_chunks)
    digits = [0] * n_chunks
    x = index
    for pos in range(n_chunks - 1, -1, -1):
        digits[pos] = x % V
        x //= V

    return "".join(valid_chunks[d] for d in digits)


def add_agct_only_barcodes(droplets: Sequence[BuiltDroplet]) -> List[BarcodedOligo]:
    """
    For each droplet.droplet_dna6:
      - create a unique barcode (AGCT-only; no M/R) using the same 5-bit->2-letter mapping style
      - return barcode + seed + droplet.droplet_dna6

    Assumptions:
      - BuiltDroplet.seed_bits exists (binary seed bits)
      - BuiltDroplet.droplet_dna6 exists (DNA6 string of seed+payload)
      - seed_dna length is derived from seed_bits: (len(seed_bits)//5) * 2 bases
    """
    if not droplets:
        return []

    # Validate droplets have DNA
    for d in droplets:
        if d.droplet_dna6 is None:
            raise ValueError(
                "Each droplet must have droplet_dna6 (set add_dna6=True when building droplets). "
            )

    valid_chunks = _get_valid_5bit_chunks_agct_only()
    V = len(valid_chunks)

    # Minimal barcode length (in 5-bit chunks) so each droplet gets a unique barcode
    n_chunks = _min_chunks_for_count(len(droplets), V)
    barcode_bit_length = 5 * n_chunks
    barcode_dna_length = 2 * n_chunks

    out: List[BarcodedOligo] = []
    for i, droplet in enumerate(droplets):
        # 1) barcode bits -> barcode DNA (AGCT only)
        barcode_bits = _index_to_barcode_bits(i, valid_chunks, n_chunks)
        barcode_dna = bits_to_dna6(barcode_bits)  # safe: chunks are AGCT-only

        # 2) extract seed_dna from droplet (based on seed_bits length)
        seed_dna_len = (len(droplet.seed_bits) // 5) * 2
        seed_dna = droplet.droplet_dna6[:seed_dna_len]

        # 3) concatenate exactly as requested: barcode + seed + droplet_dna6
        full_oligo = barcode_dna + seed_dna + droplet.droplet_dna6

        out.append(
            BarcodedOligo(
                barcode_bits=barcode_bits,
                barcode_dna=barcode_dna,
                seed_dna=seed_dna,
                droplet_dna6=droplet.droplet_dna6,
                full_oligo_dna6=full_oligo,
            )
        )

    # Sanity: all barcodes same length and contain no M/R
    for x in out:
        if len(x.barcode_bits) != barcode_bit_length:
            raise RuntimeError("Internal error: inconsistent barcode bit length.")
        if len(x.barcode_dna) != barcode_dna_length:
            raise RuntimeError("Internal error: inconsistent barcode DNA length.")
        if "M" in x.barcode_dna or "R" in x.barcode_dna:
            raise RuntimeError("Internal error: barcode contains M/R, which is not allowed.")

    return out


@dataclass(frozen=True)
class TestTube:
    """A test-tube = many samples (reads). Default: 100 samples per droplet."""

    samples: list[str]  # all mutated samples (AGCT-only after cleanup)
    samples_per_droplet: int
    total_droplets: int
    total_samples: int


def _mutate_mr_to_agct(seq: str, rng: Random) -> str:
    """
    Replace:
      M -> A or T
      R -> G or C
    Leave A/C/G/T unchanged.
    """
    out_chars: list[str] = []
    for ch in seq:
        if ch == "M":
            out_chars.append("A" if rng.random() < 0.5 else "T")
        elif ch == "R":
            out_chars.append("G" if rng.random() < 0.5 else "C")
        else:
            out_chars.append(ch)
    return "".join(out_chars)


def _deterministic_int_seed(rng_seed: int, droplet_idx: int, copy_idx: int) -> int:
    """
    Build a deterministic integer seed.

    Note: avoid seeding Random() with tuples because Python's hash randomization
    can change between processes, breaking determinism.
    """
    return (rng_seed * 1_000_000_000) + (droplet_idx * 1_000_000) + copy_idx


def build_test_tube_100_samples_per_droplet(
    droplets: Sequence[BuiltDroplet],
    *,
    samples_per_droplet: int = 100,
) -> TestTube:
    """
    1) Calls add_agct_only_barcodes(droplets)
    2) For each droplet, create `samples_per_droplet` copies of barcoded.full_oligo_dna6
    3) For each copy, scan entire string; if encounter:
         M -> replace with A or T
         R -> replace with G or C
    4) Return a TestTube object containing all samples (AGCT-only).

    Determinism:
      - replacements are randomized but deterministic given rng_seed + indices.
    """
    if samples_per_droplet <= 0:
        raise ValueError("samples_per_droplet must be positive")

    # 1) get barcoded oligos
    barcoded = add_agct_only_barcodes(droplets)

    samples: list[str] = []

    for droplet_idx, b in enumerate(barcoded):
        original = b.full_oligo_dna6

        for copy_idx in range(samples_per_droplet):
            # 2) create a copy
            seq_copy = str(original)

            # 3) check entire copy and mutate M/R
            #local_rng = Random(_deterministic_int_seed(rng_seed, droplet_idx, copy_idx))
            rng = Random()
            mutated = _mutate_mr_to_agct(seq_copy, rng)

            # Sanity: after mutation, there should be no M/R
            if "M" in mutated or "R" in mutated:
                raise RuntimeError("Mutation failed: M/R still present in sample.")

            samples.append(mutated)

    return TestTube(
        samples=samples,
        samples_per_droplet=samples_per_droplet,
        total_droplets=len(barcoded),
        total_samples=len(samples),
    )

def mix_test_tube(tube: TestTube) -> TestTube:
    """
    Randomly shuffles (mixes) all samples in the test tube.

    The content stays the same, only the order is randomized.
    """
    mixed_samples = list(tube.samples)  # copy
    shuffle(mixed_samples)              # in-place random shuffle

    return TestTube(
        samples=mixed_samples,
        samples_per_droplet=tube.samples_per_droplet,
        total_droplets=tube.total_droplets,
        total_samples=tube.total_samples,
    )