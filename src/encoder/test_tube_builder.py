from __future__ import annotations

from dataclasses import dataclass
from random import Random, shuffle
from typing import List, Sequence

from src.encoder.bit_word_map import BITS_TO_WORD
from src.encoder.config import EncoderConfig
from src.encoder.droplet_builder import BuiltDroplet, bits_to_dna6


@dataclass(frozen=True)
class BarcodedOligo:

    barcode_bits: str     # binary (multiple of 5)
    barcode_dna: str      # A/C/G/T only (no M/R)
    seed_dna: str         # extracted from the droplet (DNA6, but seed part is A/C/G/T only in your case)
    droplet_dna6: str     # original droplet DNA6 (seed+payload DNA6)
    full_oligo_dna6: str  # barcode + seed + droplet_dna6  (as requested)


def _get_valid_5bit_chunks_agct_only() -> list[str]:
    agct = EncoderConfig.AGCT
    valid: list[str] = []
    for bits5, word2 in BITS_TO_WORD.items():
        if all(ch in agct for ch in word2):
            valid.append(bits5)

    valid.sort()
    if not valid:
        raise RuntimeError("No AGCT-only chunks exist in BITS_TO_WORD.")
    return valid


def _min_chunks_for_count(count: int, base: int) -> int:
    if count <= 0:
        return 1
    n = 1
    cap = base
    while cap < count:
        n += 1
        cap *= base
    return n


def _index_to_barcode_bits(index: int, valid_chunks: list[str], n_chunks: int) -> str:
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

    if not droplets:
        return []

    for d in droplets:
        if d.droplet_dna6 is None:
            raise ValueError(
                "Each droplet must have droplet_dna6 (set add_dna6=True when building droplets). "
            )

    valid_chunks = _get_valid_5bit_chunks_agct_only()
    V = len(valid_chunks)

    n_chunks = _min_chunks_for_count(len(droplets), V)
    barcode_bit_length = 5 * n_chunks
    barcode_dna_length = 2 * n_chunks

    out: List[BarcodedOligo] = []
    for i, droplet in enumerate(droplets):
        barcode_bits = _index_to_barcode_bits(i, valid_chunks, n_chunks)
        barcode_dna = bits_to_dna6(barcode_bits)

        seed_dna_len = (len(droplet.seed_bits) // 5) * 2
        seed_dna = droplet.droplet_dna6[:seed_dna_len]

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
    samples: list[str]  # all mutated samples (AGCT-only after cleanup)
    samples_per_droplet: int
    total_droplets: int
    total_samples: int


def _mutate_mr_to_agct(seq: str, rng: Random) -> str:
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
    return (rng_seed * 1_000_000_000) + (droplet_idx * 1_000_000) + copy_idx


def build_test_tube_100_samples_per_droplet(
    droplets: Sequence[BuiltDroplet],
    *,
    samples_per_droplet: int = 100,
) -> TestTube:
    if samples_per_droplet <= 0:
        raise ValueError("samples_per_droplet must be positive")

    barcoded = add_agct_only_barcodes(droplets)
    samples: list[str] = []

    for droplet_idx, b in enumerate(barcoded):
        original = b.full_oligo_dna6

        for copy_idx in range(samples_per_droplet):
            seq_copy = str(original)

            rng = Random()
            mutated = _mutate_mr_to_agct(seq_copy, rng)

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
    mixed_samples = list(tube.samples)  # copy
    shuffle(mixed_samples)              # in-place random shuffle

    return TestTube(
        samples=mixed_samples,
        samples_per_droplet=tube.samples_per_droplet,
        total_droplets=tube.total_droplets,
        total_samples=tube.total_samples,
    )