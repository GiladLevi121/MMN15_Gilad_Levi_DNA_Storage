from src.encoder.config import EncoderConfig
from src.encoder.encoder_util import read_binary_input, split_to_segments
from src.encoder.seeds_generator import generate_agct_only_seeds_auto, assign_degree_from_seeds
from src.encoder.droplet_builder import build_droplets_seed_plus_payload
from src.encoder.test_tube_builder import add_agct_only_barcodes, build_test_tube_100_samples_per_droplet



def main():
    cfg = EncoderConfig()

    bits = read_binary_input(cfg.input_path)
    segments, pad_len = split_to_segments(bits, cfg.segment_size)
    print("\nSegments has been split \n--------------------------------------------")

    raw_binary_seeds, seed_bit_len, payload_padding = generate_agct_only_seeds_auto(cfg.segment_size, cfg.uniq_droplets_num)
    print(f"Number of seeds generated: {len(raw_binary_seeds)}")
    print(f"Seed bit length: {seed_bit_len}")
    print("--------------------------------------------")

    seeds_with_d = assign_degree_from_seeds(raw_binary_seeds)
    print("First 20 seeds (seed_bits, seed_decimal, degree):")
    for i, s in enumerate(seeds_with_d[:20]):
        print(f"{i:02d}: seed={s.seed_bits}, dec={s.seed_decimal}, d={s.degree}")
    print("--------------------------------------------")

    droplets = build_droplets_seed_plus_payload(seeds_with_d, segments, add_dna6=True)
    print(f"Number of droplets generated: {len(droplets)}")
    print(droplets[0].segment_indices, droplets[0].payload_bits, droplets[0].droplet_bits, droplets[0].droplet_dna6)

    barcoded = add_agct_only_barcodes(droplets)
    print(barcoded[0].barcode_dna, barcoded[0].full_oligo_dna6)



    #tube = build_test_tube_100_samples_per_droplet(droplets, samples_per_droplet=100, rng_seed=123)
    #print(tube.total_droplets, tube.total_samples)
    #print(tube.samples[0])

    #dna_encode
    #test_lab



if __name__ == "__main__":
    main()