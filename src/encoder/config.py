from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class EncoderConfig:
    input_path: str = str(Path(__file__).resolve().parents[2] / "data" / "input_binary_file.txt")
    segment_size: int = 5
    d1: int = 1
    d2: int = 2
    uniq_droplets_num: int = 500
    AGCT = {"A", "C", "G", "T"}
