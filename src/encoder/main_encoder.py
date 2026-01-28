from src.encoder.config import EncoderConfig
from src.encoder.encoder_util import read_binary_input, split_to_segments
from src.encoder.seeds_generator import generate_agct_only_seeds_auto

def main():
    cfg = EncoderConfig()

    bits = read_binary_input(cfg.input_path)
    segments, pad_len = split_to_segments(bits, cfg.segment_size)
    print("\nSegments has been split \n--------------------------------------------")

    binary_seeds, seed_bit_len, payload_padding = generate_agct_only_seeds_auto(cfg.segment_size, cfg.uniq_droplets_num)

    print(f"Number of seeds generated: {len(binary_seeds)}")
    print(f"Seed bit length: {seed_bit_len}")
    print(f"Payload padding bits: {payload_padding}")
    #seeds_n_degrees = generate_degrees(seeds, )
    #seed_degree_segments =
    #seeds_n_payload
    #dna_encode
    #test_lab



if __name__ == "__main__":
    main()