"""Structural detectors for Egyptian identifiers. No network, no fuzzy guessing."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

from .normalize import DIGITS, normalize_with_map

NATIONAL_ID = re.compile(r"(?<!\d)([23]\d{13})(?!\d)")
MOBILE = re.compile(r"(?<![0-9])(?:\+?20[\s-]?|0)?1[0125](?:[\s-]?\d){8}(?!\d)")
IBAN_CANDIDATE = re.compile(r"(?<![A-Z0-9])(?:EG|SA)(?:[ ]?[A-Z0-9]){2,40}")
CARD_CANDIDATE = re.compile(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)")
EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)+(?![\w-])")

GOVERNORATES = {
    1,
    2,
    3,
    4,
    5,
    6,
    7,
    8,
    9,
    10,
    11,
    12,
    13,
    14,
    15,
    16,
    17,
    18,
    19,
    21,
    22,
    23,
    24,
    25,
    26,
    27,
    28,
    29,
    31,
    32,
    33,
    34,
    35,
}


@dataclass(frozen=True)
class Entity:
    kind: str
    value: str
    start: int
    end: int
    valid: bool = True

    def as_dict(self) -> dict[str, object]:
        return {"type": self.kind, "value": self.value, "start": self.start, "end": self.end}


def egypt_national_id_valid(value: str) -> bool:
    if not (value.isdigit() and len(value) == 14 and value[0] in "23"):
        return False
    century = 1900 if value[0] == "2" else 2000
    year = century + int(value[1:3])
    month = int(value[3:5])
    day = int(value[5:7])
    try:
        date(year, month, day)
    except ValueError:
        return False
    governorate = int(value[7:9])
    return governorate in GOVERNORATES


def mobile_valid(value: str) -> bool:
    digits = canonical_mobile(value)
    return len(digits) == 11 and digits[:3] in {"010", "011", "012", "015"} and digits.isdigit()


def canonical_mobile(value: str) -> str:
    value = "".join(DIGITS.get(char, char) for char in value)
    digits = re.sub(r"\D", "", value)
    if digits.startswith("20"):
        digits = "0" + digits[2:]
    if not digits.startswith("0"):
        digits = "0" + digits
    return digits


def luhn_valid(digits: str) -> bool:
    if not digits.isdigit() or not 13 <= len(digits) <= 19:
        return False
    total = 0
    for index, char in enumerate(reversed(digits)):
        digit = int(char)
        if index % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total % 10 == 0


def iban_valid(value: str) -> bool:
    compact = re.sub(r"[^A-Z0-9]", "", value.upper())
    if not (
        (compact.startswith("EG") and len(compact) == 29) or (compact.startswith("SA") and len(compact) == 24)
    ):
        return False
    if not compact[2:4].isdigit():
        return False
    rearranged = compact[4:] + compact[:4]
    numeric: list[str] = []
    for char in rearranged:
        numeric.append(str(ord(char) - 55) if char.isalpha() else char)
    return int("".join(numeric)) % 97 == 1


def _add(entities: list[Entity], kind: str, value: str, start: int, end: int) -> None:
    if any(not (end <= item.start or start >= item.end) for item in entities):
        return
    entities.append(Entity(kind, value, start, end))


def detect(text: str) -> list[Entity]:
    normalized, mapping = normalize_with_map(text)
    entities: list[Entity] = []

    for match in NATIONAL_ID.finditer(normalized):
        if not egypt_national_id_valid(match.group(1)):
            continue
        start, end = mapping[match.start()], mapping[match.end() - 1] + 1
        _add(entities, "national_id", match.group(1), start, end)

    for match in MOBILE.finditer(normalized):
        if not mobile_valid(match.group(0)):
            continue
        canonical = canonical_mobile(match.group(0))
        start, end = mapping[match.start()], mapping[match.end() - 1] + 1
        _add(entities, "mobile", canonical, start, end)

    for match in IBAN_CANDIDATE.finditer(normalized):
        parts = match.group(0).split(" ")
        chosen: tuple[str, int, int] | None = None
        for first in range(len(parts)):
            for last in range(len(parts), first, -1):
                trial = "".join(parts[first:last])
                if iban_valid(trial):
                    chosen = (trial, first, last)
                    break
            if chosen:
                break
        if chosen is None:
            continue
        trial, first, last = chosen
        source = " ".join(parts[first:last])
        start_index = match.start() + sum(len(part) + 1 for part in parts[:first])
        compact = re.sub(r"[^A-Z0-9]", "", trial)
        start, end = mapping[start_index], mapping[start_index + len(source) - 1] + 1
        _add(entities, "iban", compact, start, end)

    taken = [(item.start, item.end) for item in entities]
    for match in CARD_CANDIDATE.finditer(normalized):
        digits = re.sub(r"\D", "", match.group(0))
        if not luhn_valid(digits):
            continue
        start, end = mapping[match.start()], mapping[match.end() - 1] + 1
        if any(not (end <= left or start >= right) for left, right in taken):
            continue
        _add(entities, "card", digits, start, end)

    for match in EMAIL.finditer(normalized):
        start, end = mapping[match.start()], mapping[match.end() - 1] + 1
        _add(entities, "email", match.group(0).lower(), start, end)

    return sorted(entities, key=lambda item: (item.start, item.end))
