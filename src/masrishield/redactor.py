"""Reversible redaction: deterministic placeholders plus exact restore."""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field

from .detectors import Entity, detect

KIND_LABELS = {
    "national_id": "NID",
    "mobile": "MOB",
    "iban": "IBAN",
    "card": "CARD",
    "email": "EMAIL",
}


@dataclass(frozen=True)
class Token:
    placeholder: str
    kind: str
    original: str

    def as_dict(self) -> dict[str, str]:
        return {"placeholder": self.placeholder, "type": self.kind, "original": self.original}


@dataclass
class Redaction:
    text: str
    entities: list[Entity]
    tokens: list[Token] = field(default_factory=list)
    elapsed_ms: float = 0.0

    @property
    def found(self) -> int:
        return len(self.entities)

    def counts(self) -> dict[str, int]:
        result: dict[str, int] = {}
        for entity in self.entities:
            result[entity.kind] = result.get(entity.kind, 0) + 1
        return result

    def as_dict(self) -> dict[str, object]:
        return {
            "text": self.text,
            "entities": [entity.as_dict() for entity in self.entities],
            "tokens": [token.as_dict() for token in self.tokens],
            "counts": self.counts(),
            "elapsed_ms": self.elapsed_ms,
        }


def _safe_prefix(text: str, prefix: str) -> str:
    candidate = prefix
    while f"[[{candidate}-" in text:
        candidate += "X"
    return candidate


def redact(text: str, prefix: str = "MS", measure: bool = True) -> Redaction:
    if not isinstance(text, str):
        raise TypeError("redact() expects a string")
    started = time.perf_counter()
    entities = detect(text)
    safe = _safe_prefix(text, prefix)
    counters: dict[str, int] = {}
    tokens: list[Token] = []
    parts: list[str] = []
    cursor = 0
    for entity in entities:
        label = KIND_LABELS[entity.kind]
        counters[label] = counters.get(label, 0) + 1
        placeholder = f"[[{safe}-{label}-{counters[label]}]]"
        tokens.append(Token(placeholder, entity.kind, text[entity.start : entity.end]))
        parts.append(text[cursor : entity.start])
        parts.append(placeholder)
        cursor = entity.end
    parts.append(text[cursor:])
    elapsed = (time.perf_counter() - started) * 1000 if measure else 0.0
    return Redaction("".join(parts), entities, tokens, elapsed)


def restore(text: str, tokens: list[Token]) -> str:
    if not isinstance(text, str):
        raise TypeError("restore() expects a string")
    restored = text
    for token in sorted(tokens, key=lambda item: len(item.placeholder), reverse=True):
        restored = restored.replace(token.placeholder, token.original)
    return restored


def placeholder_pattern(prefix: str = "MS") -> re.Pattern[str]:
    """Find any placeholder of this shape, even one whose token map was lost."""
    return re.compile(r"\[\[" + re.escape(prefix) + r"X*-[A-Z]+-\d+\]\]")


def scrub_placeholders(text: str) -> str:
    """Replace leftover placeholders with a neutral marker (never leak surrounding data)."""
    return placeholder_pattern().sub("[[MS-REDACTED]]", text)
