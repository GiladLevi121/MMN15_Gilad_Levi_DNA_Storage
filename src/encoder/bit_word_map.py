
# 5-bit string -> 2-letter word
BITS_TO_WORD: dict[str, str] = {
    "00000": "AA",
    "00001": "AC",
    "00010": "AG",
    "00011": "AT",
    "00100": "AM",
    "00101": "AR",
    "00110": "CA",
    "00111": "CC",
    "01000": "CG",
    "01001": "CT",
    "01010": "CM",
    "01011": "CR",
    "01100": "GA",
    "01101": "GC",
    "01110": "GG",
    "01111": "GT",
    "10000": "GM",
    "10001": "GR",
    "10010": "TA",
    "10011": "TC",
    "10100": "TG",
    "10101": "TT",
    "10110": "TM",
    "10111": "TR",
    "11000": "MA",
    "11001": "MC",
    "11010": "MG",
    "11011": "MT",
    "11100": "MM",
    "11101": "MR",
    "11110": "RA",
    "11111": "RC",
}

# inverse mapping: 2-letter word -> 5-bit string
WORD_TO_BITS: dict[str, str] = {v: k for k, v in BITS_TO_WORD.items()}


def bits_to_words(bit_string: str) -> list[str]:
    """
    Convert a binary string to a list of 2-letter words.
    Length of bit_string must be divisible by 5.
    """
    if len(bit_string) % 5 != 0:
        raise ValueError("Bit string length must be divisible by 5")

    words: list[str] = []
    for i in range(0, len(bit_string), 5):
        chunk = bit_string[i:i + 5]
        try:
            words.append(BITS_TO_WORD[chunk])
        except KeyError:
            raise ValueError(f"Invalid 5-bit chunk: {chunk}")

    return words


def words_to_bits(words: list[str]) -> str:
    """
    Convert a list of 2-letter words back to a binary string.
    """
    bits: list[str] = []
    for w in words:
        try:
            bits.append(WORD_TO_BITS[w])
        except KeyError:
            raise ValueError(f"Invalid word: {w}")

    return "".join(bits)
