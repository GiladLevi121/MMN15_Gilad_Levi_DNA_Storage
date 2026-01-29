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


from pathlib import Path
from typing import List, Optional


def write_restored_binary_file(
    segments: List[Optional[str]],
    filename: str = "restored_binary_file.txt",
) -> Path:
    """
    Writes the restored binary data to project_root/output/restored_binary_file.txt
    (two levels above this file).
    """
    project_root = Path(__file__).resolve().parent.parent.parent
    output_dir = project_root / "output"
    output_dir.mkdir(parents=True, exist_ok=True)

    file_path = output_dir / filename

    restored_bits = "".join(seg for seg in segments if seg is not None)

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(restored_bits)

    return file_path

def restoration_success_rate(
    input_filename: str = "input_binary_file.txt",
    restored_filename: str = "restored_binary_file.txt",
) -> float:
    """
    Returns the restoration success rate in [0, 1],
    defined as the fraction of matching bits between input and restored files.
    """
    project_root = Path(__file__).resolve().parent.parent.parent

    input_path = project_root / "data" / input_filename
    restored_path = project_root / "output" / restored_filename

    input_bits = input_path.read_text().strip()
    restored_bits = restored_path.read_text().strip()

    compared_len = min(len(input_bits), len(restored_bits))
    if compared_len == 0:
        return 0.0

    equal_bits = 0
    for i in range(compared_len):
        if input_bits[i] == restored_bits[i]:
            equal_bits += 1

    # if one file is longer, those extra bits are considered incorrect
    total_bits = max(len(input_bits), len(restored_bits))

    success_rate = equal_bits / total_bits
    return success_rate
