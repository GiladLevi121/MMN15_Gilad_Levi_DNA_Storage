from __future__ import annotations

from src.decoder.decoder_config import DecoderConfig
from src.decoder.decoder_util import read_tube_file
from src.decoder.extract_DNA_base import TubeGrouper, group_by_barcode, restore_dna6_from_agct_reads
from src.decoder.translat_to_binary import restore_all_droplets_bits




def main() -> None:
    cfg = DecoderConfig()
    tube_path = cfg.tube_path()

    print("Read tube")
    samples = read_tube_file(tube_path)
    print(f"Total samples read: {len(samples)}")

    if samples:
        print("\nFirst 20 samples:")
        for i, s in enumerate(samples[:20]):
            print(f"{i:02d}: {s}")

        print("\nSample length (DNA letters):", len(samples[0]))
    else:
        print("WARNING: Tube file is empty.")

    grouper = TubeGrouper(samples, barcode_dna_len=10)

    grouper.print_k_unique_samples_from_one_droplet(
        required_group_size=100,
        min_unique=2,
        n_to_print=2,
    )

    print("-----------------------------------------")

    barcode, droplet_reads = next(
        (bc, rs) for bc, rs in grouper.groups.items() if len(rs) >= 100
    )

    droplet_100 = droplet_reads[:100]
    restored = restore_dna6_from_agct_reads(droplet_100)

    print("Barcode:      ", barcode)
    print("Restored DNA6:", restored)

    print("-----------------------------------------")

    droplets_bits = restore_all_droplets_bits(
        samples,
        barcode_len=10,
        samples_per_droplet=100,
        limit_droplets=None,
    )

    print(f"Restored droplets to bits: {len(droplets_bits)}")
    print("First 3 droplets (barcode, bits_50):")
    for i, d in enumerate(droplets_bits[:3]):
        print(f"{i:02d}: {d.barcode}  {d.bits_50}")



if __name__ == "__main__":
    main()
