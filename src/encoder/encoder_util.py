from typing import List, Tuple

from src.encoder.config import EncoderConfig

AGCT = EncoderConfig.AGCT

def is_acgt_only(word: str) -> bool:
    return all(base in AGCT for base in word)

def read_binary_input(path: str) -> str:
    """
    Reads a binary file and returns a clean bit string.
    """
    with open(path, "r", encoding="utf-8") as f:
        bits = "".join(f.read().split())

    if any(b not in {"0", "1"} for b in bits):
        raise ValueError("Input file contains non-binary characters")

    return bits


def split_to_segments(bits: str, segment_size: int) -> Tuple[List[str], int]:
    """
    Pads with '0's if needed.
    Returns:
        segments : list of bit-strings
        pad_len  : number of padded bits
    """
    if segment_size <= 0:
        raise ValueError("segment_size must be positive")

    pad_len = (-len(bits)) % segment_size
    if pad_len > 0:
        bits += "0" * pad_len

    segments = [
        bits[i:i + segment_size]
        for i in range(0, len(bits), segment_size)
    ]

    return segments, pad_len
