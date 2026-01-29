from __future__ import annotations

from pathlib import Path
from typing import List


def read_tube_file(path: Path) -> List[str]:
    if not path.exists():
        raise FileNotFoundError(f"Tube file not found: {path}")

    samples: List[str] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                samples.append(line)

    return samples



