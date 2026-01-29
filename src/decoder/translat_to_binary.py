# src/decoder/translat_to_binary.py
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List
import importlib.util


# ====== New fixed format ======
BARCODE_DNA_LEN = 10  # letters
SEED_DNA_LEN = 6      # letters
PAYLOAD_DNA_LEN = 2   # letters
TOTAL_DNA_LEN = BARCODE_DNA_LEN + SEED_DNA_LEN + PAYLOAD_DNA_LEN  # 18 letters

# bits: each 2-letter "word" -> 5 bits
TOTAL_WORDS = TOTAL_DNA_LEN // 2  # 9 words
TOTAL_BITS = TOTAL_WORDS * 5      # 45 bits


@dataclass(frozen=True)
class RestoredDropletBits:
    barcode: str         # AGCT-only barcode prefix taken from the read (length=10)
    dna6_18: str          # restored full oligo (18 letters over {A,C,G,T,M,R})
    bits_45: str          # 45 bits (18 letters -> 9 words -> 9*5 bits)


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
    Majority restoration per position.
    Restores a DNA6 string over {A,C,G,T,M,R} from AGCT-only noisy reads.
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


def dna18_to_bits(dna6_18: str) -> str:
    """
    Translate 18 DNA6 letters into 45 bits using src/common/bit_word_map.py.
    Requires bit_word_map.py to provide words_to_bits(words: list[str]) -> str
    """
    if len(dna6_18) != TOTAL_DNA_LEN:
        raise ValueError(f"Expected {TOTAL_DNA_LEN} DNA letters, got {len(dna6_18)}")

    words = [dna6_18[i:i + 2] for i in range(0, TOTAL_DNA_LEN, 2)]  # 9 words
    bits = _BIT_WORD_MAP.words_to_bits(words)

    if len(bits) != TOTAL_BITS:
        raise RuntimeError(f"Expected {TOTAL_BITS} bits, got {len(bits)}")

    return bits


def restore_all_droplets_bits(
    tube_samples: list[str],
    *,
    barcode_len: int = BARCODE_DNA_LEN,
    samples_per_droplet: int = 100,
    limit_droplets: int | None = None,
) -> list[RestoredDropletBits]:
    """
    Group tube samples by barcode prefix (length = barcode_len).
    For each droplet (barcode group) that has at least `samples_per_droplet` reads:
      1) take the first `samples_per_droplet` reads
      2) restore the original DNA6 sequence (length must be 18)
      3) translate the restored DNA6 sequence into 45 bits
      4) return a list of RestoredDropletBits objects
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
        restored_dna6 = restore_dna6_from_agct_reads(reads_subset)

        # Enforce the new expected length early (catches format mistakes fast)
        if len(restored_dna6) != TOTAL_DNA_LEN:
            raise ValueError(
                f"Restored DNA6 length mismatch for barcode {bc}: "
                f"expected {TOTAL_DNA_LEN}, got {len(restored_dna6)}. "
                f"First read length={len(reads_subset[0])}"
            )

        bits_45 = dna18_to_bits(restored_dna6)

        out.append(RestoredDropletBits(barcode=bc, dna6_18=restored_dna6, bits_45=bits_45))

        if limit_droplets is not None and len(out) >= limit_droplets:
            break

    return out
