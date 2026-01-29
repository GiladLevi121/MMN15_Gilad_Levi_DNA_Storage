from __future__ import annotations

from random import Random
from typing import Iterable, Protocol, List
from dataclasses import dataclass
from typing import List, Optional

from src.encoder.config import EncoderConfig



class HasBits45(Protocol):
    bits_45: str  # 45-bit string: [barcode(25)|seed(15)|payload(5)]


@dataclass(frozen=True)
class DecodedDropletBinary:
    barcode_bits: str
    seed_bits: str
    payload_bits: str
    seed_decimal: int
    degree: int
    segment_indices: List[int]


def _calc_degree_from_seed_decimal(seed_decimal: int, d1: int, d2: int) -> int:
    """
    Must match encoder:
      rng = Random(seed_decimal)
      u = rng.random()
      degree = d1 if u < 0.5 else d2
    """
    rng = Random(seed_decimal)
    return d1 if rng.random() < 0.5 else d2


def _choose_segments_from_seed(seed_decimal: int, degree: int, num_segments: int) -> List[int]:
    """
    MUST match encoder RNG stream:
      rng = Random(seed_decimal)
      rng.random()      # consumed during degree choice (d1/d2)
      rng.sample(range(num_segments), k=degree)
    """
    if degree <= 0:
        raise ValueError("degree must be positive")
    if degree > num_segments:
        raise ValueError(f"degree={degree} cannot exceed num_segments={num_segments}")

    rng = Random(seed_decimal)
    _ = rng.random()  # consume the same draw used for choosing d1/d2
    return rng.sample(range(num_segments), k=degree)


def decode_and_calc_segments(
    droplets_bits: Iterable[HasBits45],
    *,
    num_segments: int,
    barcode_bits_len: int = 25,
    seed_bits_len: int = 15,
    payload_bits_len: int = 5,
    d1: int = EncoderConfig.d1,
    d2: int = EncoderConfig.d2,
) -> List[DecodedDropletBinary]:
    total = barcode_bits_len + seed_bits_len + payload_bits_len  # 45

    out: List[DecodedDropletBinary] = []
    for i, droplet in enumerate(droplets_bits):
        bits = droplet.bits_45
        if len(bits) != total:
            raise ValueError(f"Droplet #{i}: expected {total} bits, got {len(bits)}")
        if any(c not in "01" for c in bits):
            raise ValueError(f"Droplet #{i}: bits_45 contains non-binary chars")

        barcode_bits = bits[:barcode_bits_len]
        seed_bits = bits[barcode_bits_len:barcode_bits_len + seed_bits_len]
        payload_bits = bits[barcode_bits_len + seed_bits_len:]  # 5 bits

        seed_decimal = int(seed_bits, 2)
        degree = _calc_degree_from_seed_decimal(seed_decimal, d1, d2)
        segment_indices = _choose_segments_from_seed(seed_decimal, degree, num_segments)

        out.append(
            DecodedDropletBinary(
                barcode_bits=barcode_bits,
                seed_bits=seed_bits,
                payload_bits=payload_bits,
                seed_decimal=seed_decimal,
                degree=degree,
                segment_indices=segment_indices,
            )
        )

    return out




def _xor_bits(a: str, b: str) -> str:
    if len(a) != len(b):
        raise ValueError("XOR length mismatch")
    return "".join("1" if x != y else "0" for x, y in zip(a, b))


def _xor_many(bits_list: List[str], width: int) -> str:
    acc = "0" * width
    for s in bits_list:
        acc = _xor_bits(acc, s)
    return acc


@dataclass
class DropletEquation:
    indices: List[int]     # which segments were used
    payload: str           # XOR result (segment_size bits)


def recover_original_segments(
    decoded_droplets: List,  # list[DecodedDropletBinary] (must have .segment_indices and .payload_bits)
    *,
    num_segments: int,
    segment_size: int = 5,
    max_iters: int = 10_000,
) -> List[Optional[str]]:
    """
    Reconstructs the original segments (each is 'segment_size' bits) using peeling decoding.

    Returns: list of length num_segments where each entry is either:
      - a bitstring of length segment_size (recovered segment), or
      - None (if not recovered)

    Requirements:
      - decoded_droplets[i].payload_bits is the XOR of the chosen segments (length = segment_size)
      - decoded_droplets[i].segment_indices is the list of chosen segment indices
    """
    # Build equations
    equations: List[DropletEquation] = []
    for d in decoded_droplets:
        if len(d.payload_bits) != segment_size:
            raise ValueError(f"payload_bits must be {segment_size} bits, got {len(d.payload_bits)}")
        equations.append(DropletEquation(indices=list(d.segment_indices), payload=d.payload_bits))

    # Unknown segments (None) / known segments ('01010')
    segments: List[Optional[str]] = [None] * num_segments

    # Peeling loop
    it = 0
    progress = True
    while progress and it < max_iters:
        it += 1
        progress = False

        for eq in equations:
            # separate known/unknown indices
            unknown = []
            known_bits = []
            for idx in eq.indices:
                val = segments[idx]
                if val is None:
                    unknown.append(idx)
                else:
                    known_bits.append(val)

            # reduce payload by XORing away known segments
            reduced_payload = _xor_bits(eq.payload, _xor_many(known_bits, segment_size))

            # if exactly one unknown remains => solve it
            if len(unknown) == 1:
                u = unknown[0]
                if segments[u] is None:
                    segments[u] = reduced_payload
                    progress = True

            # (optional) sanity: if no unknowns remain, equation should be consistent
            elif len(unknown) == 0:
                # Check consistency; if inconsistent you have a bug upstream (mapping/length/seed/barcode)
                check = _xor_many([segments[i] for i in eq.indices], segment_size)  # type: ignore
                if check != eq.payload:
                    raise ValueError("Inconsistent equation detected (decoder/format mismatch)")

    return segments
