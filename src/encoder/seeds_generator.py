from __future__ import annotations
from random import Random
from typing import NamedTuple

from src.encoder.config import EncoderConfig
from src.encoder.bit_word_map import BITS_TO_WORD


def _ceil_to_multiple(x: int, m: int) -> int:
    if m <= 0:
        raise ValueError("m must be positive")
    return ((x + m - 1) // m) * m


def _get_valid_5bit_chunks_agct_only() -> list[str]:
    agct = EncoderConfig.AGCT  # {"A","C","G","T"}
    valid: list[str] = []

    for bits5, word2 in BITS_TO_WORD.items():
        if len(bits5) != 5:
            raise ValueError(f"Invalid key length in BITS_TO_WORD: {bits5!r}")
        if len(word2) != 2:
            raise ValueError(f"Invalid value length in BITS_TO_WORD[{bits5!r}]: {word2!r}")

        if all(ch in agct for ch in word2):
            valid.append(bits5)

    valid.sort()
    if not valid:
        raise RuntimeError("No valid 5-bit chunks map to AGCT-only (A/C/G/T) words.")
    return valid


def _choose_min_seed_chunks(num_required: int, base: int) -> int:
    """
    Minimal n such that base^n >= num_required (with n >= 1).
    """
    if num_required <= 0:
        return 1
    n = 1
    capacity = base
    while capacity < num_required:
        n += 1
        capacity *= base
    return n


def generate_agct_only_seeds_auto(
    payload_bit_length: int,
    num_droplets: int,
    *,
    start_index: int = 0,
) -> tuple[list[str], int, int]:

    if payload_bit_length <= 0:
        raise ValueError("payload_bit_length must be positive")
    if num_droplets < 0:
        raise ValueError("num_droplets must be non-negative")
    if start_index < 0:
        raise ValueError("start_index must be non-negative")

    # Payload padding (so payload can be chunked into 5-bit groups for mapping)
    padded_payload_len = _ceil_to_multiple(payload_bit_length, 5)
    payload_padding_bits = padded_payload_len - payload_bit_length

    # How many different seeds are needed to cover this run
    # (we generate for indices start_index..start_index+num_droplets-1)
    required = start_index + num_droplets
    if required <= 0:
        return [], 5, payload_padding_bits  # edge case: num_droplets == 0

    valid_chunks = _get_valid_5bit_chunks_agct_only()
    V = len(valid_chunks)

    # Minimal number of 5-bit chunks in the seed such that V^n >= required
    n_chunks = _choose_min_seed_chunks(required, V)
    seed_bit_length = 5 * n_chunks

    # Generate seeds by encoding i in base-V with exactly n_chunks digits
    seeds: list[str] = []
    for i in range(start_index, start_index + num_droplets):
        x = i
        digits = [0] * n_chunks
        for pos in range(n_chunks - 1, -1, -1):
            digits[pos] = x % V
            x //= V

        seed_bits = "".join(valid_chunks[d] for d in digits)
        seeds.append(seed_bits)

    return seeds, seed_bit_length, payload_padding_bits


def calc_seed_bit_length_for_num_droplets(num_droplets: int, *, start_index: int = 0) -> int:
    if num_droplets < 0:
        raise ValueError("num_droplets must be non-negative")
    if start_index < 0:
        raise ValueError("start_index must be non-negative")

    valid_chunks = _get_valid_5bit_chunks_agct_only()
    V = len(valid_chunks)
    required = start_index + num_droplets
    n_chunks = _choose_min_seed_chunks(required, V)
    return 5 * n_chunks


class SeedWithDegree(NamedTuple):
    seed_bits: str
    seed_decimal: int
    degree: int


def assign_degree_from_seeds(raw_binary_seeds: list[str]) -> list[SeedWithDegree]:
    d1 = EncoderConfig.d1
    d2 = EncoderConfig.d2

    if d1 <= 0 or d2 <= 0:
        raise ValueError("EncoderConfig.d1 and EncoderConfig.d2 must be positive integers")

    out: list[SeedWithDegree] = []

    for seed_bits in raw_binary_seeds:
        if not seed_bits or any(c not in "01" for c in seed_bits):
            raise ValueError(f"Invalid binary seed: {seed_bits!r}")

        seed_decimal = int(seed_bits, 2)

        # random number based on seed
        rng = Random(seed_decimal)
        u = rng.random()  # in [0.0, 1.0)

        degree = d1 if u < 0.5 else d2

        out.append(SeedWithDegree(seed_bits=seed_bits, seed_decimal=seed_decimal, degree=degree))

    return out