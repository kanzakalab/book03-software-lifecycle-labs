"""What bangla-num was for: Bangla digits for the PDF copy. Bengali digit zero is U+09E6; the rest follow it."""

BANGLA_DIGITS = str.maketrans("0123456789", "".join(chr(0x09E6 + d) for d in range(10)))


def bangla_digits(text: str) -> str:
    return text.translate(BANGLA_DIGITS)
