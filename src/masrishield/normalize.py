"""Arabic normalization with an index map back to the original text."""

from __future__ import annotations

import unicodedata

ARABIC_INDIC = "٠١٢٣٤٥٦٧٨٩"
EXTENDED_ARABIC_INDIC = "۰۱۲۳۴۵۶۷۸۹"
DIGITS = {
    **{ch: str(i) for i, ch in enumerate(ARABIC_INDIC)},
    **{ch: str(i) for i, ch in enumerate(EXTENDED_ARABIC_INDIC)},
}
DIGIT_MAP = str.maketrans(DIGITS)
BIDI = {
    "؜",
    "‎",
    "‏",
    "‪",
    "‫",
    "‬",
    "‭",
    "‮",
    "⁦",
    "⁧",
    "⁨",
    "⁩",
}
SEPARATORS = {"٫": ".", "٬": ",", "،": ","}


def normalize_with_map(text: str) -> tuple[str, list[int]]:
    """Return NFKC-normalized text and, for every output character, its source index."""
    output: list[str] = []
    source: list[int] = []
    for index, char in enumerate(text):
        if char in BIDI:
            continue
        if char in DIGITS:
            char = DIGITS[char]
        elif char in SEPARATORS:
            char = SEPARATORS[char]
        elif char == "−":
            char = "-"
        for result in unicodedata.normalize("NFKC", char):
            output.append(result)
            source.append(index)
    return "".join(output), source


def normalize(text: str) -> str:
    return normalize_with_map(text)[0]


def fold_arabic(text: str) -> str:
    """Loose matching key: alef variants, taa marbuta, alef maqsura, diacritics."""
    value = normalize(text).casefold()
    value = value.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
    value = value.replace("ى", "ي").replace("ة", "ه")
    value = "".join(ch for ch in value if not "ً" <= ch <= "ْ")
    return " ".join(value.split())
