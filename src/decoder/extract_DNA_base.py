from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple, Set

DNA_COLORS = {
    "A": "\033[32m",  # green
    "C": "\033[34m",  # blue
    "G": "\033[33m",  # yellow
    "T": "\033[31m",  # red
}

ANSI_RESET = "\033[0m"


def colorize_dna(seq: str) -> str:
    out = []
    for ch in seq:
        color = DNA_COLORS.get(ch)
        if color:
            out.append(f"{color}{ch}{ANSI_RESET}")
        else:
            out.append(ch)  # fallback (should not happen)
    return "".join(out)

def hamming_distance(a: str, b: str) -> int:
    if len(a) != len(b):
        raise ValueError("Strings must have same length for Hamming distance")
    return sum(1 for x, y in zip(a, b) if x != y)


@dataclass
class DropletGroup:
    barcode: str
    samples: List[str]


class TubeGrouper:

    def __init__(self, samples: List[str], *, barcode_dna_len: int) -> None:
        if not samples:
            raise ValueError("Samples list is empty")

        self.samples = samples
        self.barcode_dna_len = barcode_dna_len

        L = len(samples[0])
        if any(len(s) != L for s in samples):
            raise ValueError("All samples must have the same length")

        if barcode_dna_len <= 0 or barcode_dna_len >= L:
            raise ValueError("Invalid barcode_dna_len")

        self.groups: Dict[str, List[str]] = {}
        for s in samples:
            bc = s[:barcode_dna_len]
            self.groups.setdefault(bc, []).append(s)

    def group_sizes(self) -> List[Tuple[str, int]]:

        out = [(bc, len(v)) for bc, v in self.groups.items()]
        out.sort(key=lambda x: x[1], reverse=True)
        return out

    def find_group_with_variation(
        self,
        *,
        min_differences: int = 2,
        min_examples: int = 20,
    ) -> DropletGroup:

        for bc, size in self.group_sizes():
            if size < min_examples:
                continue

            samples = self.groups[bc]
            ref = samples[0]

            varied = [
                s for s in samples
                if hamming_distance(ref, s) >= min_differences
            ]

            if len(varied) >= min_examples:
                return DropletGroup(barcode=bc, samples=varied)

        raise RuntimeError("No droplet group with sufficient variation found")

    def print_samples_from_one_droplet(
        self,
        *,
        min_differences: int = 2,
        n_to_print: int = 30,
    ) -> None:

        group = self.find_group_with_variation(
            min_differences=min_differences,
            min_examples=min(20, n_to_print),
        )

        full_group = self.groups[group.barcode]
        ref = full_group[0]

        print("\n=== Droplet sample inspection ===")
        print(f"Barcode: {group.barcode}")
        print(f"Total samples in droplet: {len(full_group)}")
        print(f"Reference sample:\n{ref}\n")

        printed = 0
        for s in full_group:
            dist = hamming_distance(ref, s)
            if dist >= min_differences:
                print(f"dist={dist:2d}  {s}")
                printed += 1
                if printed >= n_to_print:
                    break

    def find_group_with_at_least_k_unique(
            self,
            *,
            required_group_size: int = 100,
            min_unique: int = 2,
    ) -> DropletGroup:
        """
        Find a droplet group with at least `required_group_size` samples,
        where the group contains at least `min_unique` UNIQUE sequences.
        Returns the group with its unique samples (deduplicated).
        """
        for bc, size in self.group_sizes():
            if size < required_group_size:
                continue

            group = self.groups[bc]
            unique_list = list(dict.fromkeys(group))  # preserves order, removes duplicates

            if len(unique_list) >= min_unique:
                return DropletGroup(barcode=bc, samples=unique_list)

        raise RuntimeError(
            f"No droplet found with >= {required_group_size} samples and >= {min_unique} unique samples."
        )

    def print_k_unique_samples_from_one_droplet(
            self,
            *,
            required_group_size: int = 100,
            min_unique: int = 30,
            n_to_print: int = 30,
    ) -> None:
        """
        Prints up to n_to_print UNIQUE samples from one droplet
        that has at least min_unique unique sequences.
        """
        group = self.find_group_with_at_least_k_unique(
            required_group_size=required_group_size,
            min_unique=min_unique,
        )

        full_group = self.groups[group.barcode]
        unique_samples = group.samples

        print("\n=== Droplet with enough unique samples ===")
        print(f"Barcode: {group.barcode}")
        print(f"Total samples in droplet: {len(full_group)}")
        print(f"Unique samples in droplet: {len(unique_samples)}\n")

        for i, s in enumerate(unique_samples[:n_to_print]):
            print(f"{i:03d}: {colorize_dna(s)}")


def restore_dna6_from_agct_reads(samples: List[str]) -> str:

    if not samples:
        raise ValueError("samples is empty")

    L = len(samples[0])
    if any(len(s) != L for s in samples):
        raise ValueError("Not all samples are the same length")

    restored: List[str] = []

    for i in range(L):
        bases: Set[str] = set(s[i] for s in samples)

        # expected bases are only A/C/G/T (because you already replaced M/R in tube)
        bases.discard("\n")
        bases.discard("\r")

        at = bases.intersection({"A", "T"})
        cg = bases.intersection({"C", "G"})

        if at and not cg:
            # some A/T variation at this index
            restored.append("M" if at == {"A", "T"} else next(iter(at)))
        elif cg and not at:
            # some C/G variation at this index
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


def group_by_barcode(samples: List[str], barcode_len: int = 6) -> Dict[str, List[str]]:
    groups: Dict[str, List[str]] = {}
    for s in samples:
        bc = s[:barcode_len]
        groups.setdefault(bc, []).append(s)
    return groups