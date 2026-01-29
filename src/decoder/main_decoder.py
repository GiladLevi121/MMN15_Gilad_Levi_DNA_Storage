from __future__ import annotations

from src.decoder.decoder_config import DecoderConfig
from src.decoder.decoder_util import read_tube_file
from src.decoder.extract_DNA_base import TubeGrouper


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

    grouper = TubeGrouper(samples, barcode_dna_len=6)

    grouper.print_k_unique_samples_from_one_droplet(
        required_group_size=100,
        min_unique=2,
        n_to_print=2,
    )

if __name__ == "__main__":
    main()
