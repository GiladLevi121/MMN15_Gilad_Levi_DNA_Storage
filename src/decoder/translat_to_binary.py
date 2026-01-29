from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List
import importlib.util


@dataclass(frozen=True)
class RestoredDropletBits:
    barcode: str
    dna6_20: str   # restored 20 letters over {A,C,G,T,M,R}
    bits_50: str   # 50 bits (20 letters -> 10 words -> 10*5 bits)


def _load_bit_word_map_module():
    """
    Loads src/common/bit_word_map.py as a module via file path, no package needed.
    """
    src_dir = Path(__file__).resolve().parents[1]      # src/
    map_path = src_dir / "common" / "bit_word_map.py"  # src/common/bit_word_map.py

    if not map_path.exists():
        raise FileNotFoundError(f"bit_word_map.py not found at: {map_path}")

    spec = importlib.util.spec_from_file_location("bit_word_map", map_path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Failed creating import spec for bit_word_map")

    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_BIT_WORD_MAP = _load_bit_word_map_module()


def restore_dna6_from_agct_reads(samples: List[str]) -> str:
    """
    Restore the ORIGINAL DNA6 (A,C,G,T,M,R) sequence (FULL 20 letters) from 100 reads.

    Per position:
      - if both A and T observed -> 'M'
      - if both C and G observed -> 'R'
      - else -> the single observed base (A/C/G/T)
      - fallback (unexpected mix): majority among A/C/G/T
    """
    if not samples:
        raise ValueError("samples is empty")

    L = len(samples[0])
    if any(len(s) != L for s in samples):
        raise ValueError("Not all samples have same length")

    restored: List[str] = []
    for i in range(L):
        bases = set(s[i] for s in samples)

        at = bases & {"A", "T"}
        cg = bases & {"C", "G"}

        if at and not cg:
            restored.append("M" if at == {"A", "T"} else next(iter(at)))
        elif cg and not at:
            restored.append("R" if cg == {"C", "G"} else next(iter(cg)))
        elif len(bases) == 1:
            restored.append(next(iter(bases)))
        else:
            counts: Dict[str, int] = {}
            for s in samples:
                b = s[i]
                counts[b] = counts.get(b, 0) + 1
            restored.append(max(counts.items(), key=lambda kv: kv[1])[0])

    return "".join(restored)


def dna20_to_bits(dna6_20: str) -> str:
    """
    Translate 20 DNA letters into 50 bits using src/common/bit_word_map.py.
    Requires bit_word_map.py to provide words_to_bits(words: list[str]) -> str
    """
    if len(dna6_20) != 20:
        raise ValueError(f"Expected 20 DNA letters, got {len(dna6_20)}")

    words = [dna6_20[i:i + 2] for i in range(0, 20, 2)]  # 10 words
    bits = _BIT_WORD_MAP.words_to_bits(words)

    if len(bits) != 50:
        raise RuntimeError(f"Expected 50 bits, got {len(bits)}")

    return bits


def restore_all_droplets_bits(
    tube_samples: list[str],
    *,
    barcode_len: int = 10,
    samples_per_droplet: int = 100,
    limit_droplets: int | None = None,
) -> list[RestoredDropletBits]:
    """
    Group tube samples by barcode prefix (length = barcode_len).
    For each droplet (barcode group) that has at least `samples_per_droplet` reads:
      1) take the first `samples_per_droplet` reads
      2) restore the original 20-letter DNA6 sequence (A,C,G,T,M,R)
      3) translate the 20-letter DNA6 sequence into 50 bits
      4) return a list of RestoredDropletBits objects

    If limit_droplets is not None, stop after producing that many droplets.
    """
    groups: dict[str, list[str]] = {}
    for s in tube_samples:
        if len(s) < barcode_len:
            continue
        bc = s[:barcode_len]
        groups.setdefault(bc, []).append(s)

    barcodes_sorted = sorted(groups.keys())

    out: list[RestoredDropletBits] = []
    for bc in barcodes_sorted:
        reads = groups[bc]
        if len(reads) < samples_per_droplet:
            continue

        reads_subset = reads[:samples_per_droplet]

        restored_dna6_20 = restore_dna6_from_agct_reads(reads_subset)
        bits_50 = dna20_to_bits(restored_dna6_20)

        out.append(RestoredDropletBits(barcode=bc, dna6_20=restored_dna6_20, bits_50=bits_50))

        if limit_droplets is not None and len(out) >= limit_droplets:
            break

    return out
