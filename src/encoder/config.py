from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class EncoderConfig:
    input_path: str = str(Path(__file__).resolve().parents[2] / "data" / "input_binary_file.txt")
    src_dir_path: str = str(Path(__file__).resolve().parents[1] / "common")
    segment_size: int = 5
    d1: int = 1
    d2: int = 5
    uniq_droplets_num: int = 1000
    AGCT = {"A", "C", "G", "T"}
    samples_per_droplet: int = 100
