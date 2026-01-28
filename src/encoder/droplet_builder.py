from __future__ import annotations

from dataclasses import dataclass
from random import Random
from typing import List, Sequence

from src.encoder.bit_word_map import BITS_TO_WORD
from src.encoder.seeds_generator import SeedWithDegree


@dataclass(frozen=True)
class BuiltDroplet:
    seed_bits: str
    seed_decimal: int
    degree: int
    segment_indices: List[int]
    payload_bits: str
    droplet_bits: str           # seed_bits + payload_bits
    droplet_dna6: str | None    # optional: mapped using BITS_TO_WORD (includes M/R)


def xor_bits(bitstrings: Sequence[str]) -> str:
    if not bitstrings:
        raise ValueError("xor_bits requires at least one bitstring")
    L = len(bitstrings[0])
    if any(len(b) != L for b in bitstrings):
        raise ValueError("All bitstrings must have the same length")

    out = []
    for i in range(L):
        acc = 0
        for b in bitstrings:
            acc ^= (b[i] == "1")
        out.append("1" if acc else "0")
    return "".join(out)


def bits_to_dna6(bits: str) -> str:
    """
    Map bitstring length multiple of 5 into 2-letter words (A/C/G/T/M/R) using BITS_TO_WORD.
    """
    if len(bits) % 5 != 0:
        raise ValueError(f"bits length must be multiple of 5, got {len(bits)}")
    dna = []
    for i in range(0, len(bits), 5):
        chunk = bits[i:i+5]
        word = BITS_TO_WORD.get(chunk)
        if word is None:
            raise ValueError(f"Missing mapping for 5-bit chunk: {chunk}")
        dna.append(word)
    return "".join(dna)


def choose_segments_from_seed(seed_decimal: int, degree: int, num_segments: int) -> List[int]:
    """
    Deterministically choose `degree` unique segment indices based on the seed.

    IMPORTANT:
    You already used Random(seed_decimal).random() to choose d1/d2.
    To keep the RNG stream consistent, we replay that first draw here (consume 1 random),
    then sample indices.
    """
    if degree <= 0:
        raise ValueError("degree must be positive")
    if degree > num_segments:
        raise ValueError(f"degree={degree} cannot exceed num_segments={num_segments}")

    rng = Random(seed_decimal)
    _ = rng.random()  # consume the same draw used for choosing d1/d2
    return rng.sample(range(num_segments), k=degree)


def build_droplets_seed_plus_payload(
    seeds_with_degrees: Sequence[SeedWithDegree],
    segments: Sequence[str],
    *,
    add_dna6: bool = True,
) -> List[BuiltDroplet]:
    """
    For each (seed_bits, seed_decimal, degree):
      - choose segment indices deterministically
      - XOR selected segments -> payload_bits
      - droplet_bits = seed_bits + payload_bits
      - optionally droplet_dna6 from droplet_bits

    Assumes all segments have same bit-length (e.g., 5).
    """
    if not segments:
        raise ValueError("segments cannot be empty")

    seg_len = len(segments[0])
    if any(len(s) != seg_len for s in segments):
        raise ValueError("All segments must have the same bit length")

    droplets: List[BuiltDroplet] = []
    for s in seeds_with_degrees:
        idxs = choose_segments_from_seed(s.seed_decimal, s.degree, len(segments))
        payload_bits = xor_bits([segments[i] for i in idxs])
        droplet_bits = s.seed_bits + payload_bits  # seed + payload

        droplet_dna6 = bits_to_dna6(droplet_bits) if add_dna6 else None

        droplets.append(
            BuiltDroplet(
                seed_bits=s.seed_bits,
                seed_decimal=s.seed_decimal,
                degree=s.degree,
                segment_indices=idxs,
                payload_bits=payload_bits,
                droplet_bits=droplet_bits,
                droplet_dna6=droplet_dna6,
            )
        )

    return droplets
