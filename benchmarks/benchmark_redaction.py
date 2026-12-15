#!/usr/bin/env python3
"""Measure redact+restore latency on a realistic bilingual support message."""

from __future__ import annotations

import statistics
import time

from masrishield import redact, restore

MESSAGE = (
    "عميل من القاهرة، رقم البطاقة ٢٩٨٠١٠١١٢٣٤٥٦٧، موبايل ٠١٠١٢٣٤٥٦٧٨، "
    "وإيميل a.hassan@example.com. Card on file 4111 1111 1111 1111 and IBAN "
    "EG801234567890123456789012345. يرجى المراجعة قبل نهاية اليوم."
)


def main() -> int:
    iterations = 2000
    for _ in range(20):
        redact(MESSAGE, measure=False)
    timings: list[float] = []
    for _ in range(iterations):
        started = time.perf_counter()
        result = redact(MESSAGE, measure=False)
        restore(result.text, result.tokens)
        timings.append((time.perf_counter() - started) * 1000)
    timings.sort()
    print(f"characters: {len(MESSAGE)}")
    print(f"entities: {redact(MESSAGE, measure=False).found}")
    print(f"runs: {iterations}")
    print(f"median: {statistics.median(timings):.4f} ms")
    print(f"p95: {timings[int(iterations * 0.95)]:.4f} ms")
    print(f"p99: {timings[int(iterations * 0.99)]:.4f} ms")
    print(f"max: {timings[-1]:.4f} ms")
    print(f"mean: {statistics.mean(timings):.4f} ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
