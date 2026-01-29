from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class DecoderConfig:
    """
    Configuration for the decoder.
    For now: only file paths.
    """
    # decoder/ is under src/, next to common/
    SRC_DIR: Path = Path(__file__).resolve().parents[1]
    COMMON_DIR: Path = SRC_DIR / "common"

    TUBE_FILENAME: str = "tube_50000_samples.txt"

    NUM_SEGMENTS: int = 384
    SEED_BITS_LEN: int = 15
    SEGMENT_BITS_LEN: int = 5
    D1: int = 1
    D2: int = 2
    BARCODE_LEN_DNA: int = 10

    def tube_path(self) -> Path:
        return self.COMMON_DIR / self.TUBE_FILENAME
