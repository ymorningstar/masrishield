"""MasriShield — deterministic Egyptian PII detection and reversible redaction."""

from .detectors import Entity, detect
from .redactor import Redaction, Token, redact, restore, scrub_placeholders

__version__ = "0.2.0"
__all__ = ["Entity", "Redaction", "Token", "__version__", "detect", "redact", "restore", "scrub_placeholders"]
