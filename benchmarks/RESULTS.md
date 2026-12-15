# Measured behaviour

All figures were produced by running the code in this repository on the machine below.
No number is estimated or copied from a library benchmark.

## Environment

| Component | Version |
| --- | --- |
| OS | Windows 11 Pro, build 26300 |
| Python | 3.14.0 (development venv) |
| Node.js / npm | 24.11.0 / 11.7.0 |
| TypeScript | 5.9.3 |
| Vitest | 5.1.2 |

## Test suites

| Suite | Result |
| --- | --- |
| Python (`pytest`) | 24 passed in 0.20 s |
| TypeScript (`vitest`) | 8 passed in 0.33 s |
| TypeScript build (`tsc`) | clean |

The TypeScript suite includes the six shared parity cases; both runtimes must produce the
same entity spans, redacted text, and token maps.

## Redact + restore latency

Method: 197-character bilingual support message with five entities (national ID, mobile,
email, card, IBAN). Twenty warm-up iterations, then 2,000 measured iterations; each
iteration calls `redact()` and `restore()`; wall clock from `time.perf_counter()` in
milliseconds.

| Statistic | Value |
| --- | --- |
| Median | 0.168 ms |
| p95 | 0.226 ms |
| p99 | 0.377 ms |
| Max | 1.414 ms |
| Mean | 0.181 ms |

The requirement was under 2 ms. The measured maximum over 2,000 runs stays below it; the
median is an order of magnitude lower.

## Artefact sizes

| File | Size |
| --- | --- |
| `fixtures/parity.json` | ~5 KB |
| Python package (source) | ~30 KB |
| TypeScript build (`ts/dist`, generated) | ~20 KB |

## What these numbers do not say

- No long-document benchmark. The 197-character message is a support-ticket scale input;
  a 1 MB transcript was not measured.
- No concurrency or multi-thread benchmark.
- No browser benchmark for the TypeScript package; it was tested under Node 24 only.
- No claim about regex performance on adversarial inputs; catastrophic backtracking was
  not fuzzed beyond the shipped corpus.
- The token map is intentionally reversible; encryption or access control of that map is
  the caller's responsibility.

## Reproducing

```bash
.venv/Scripts/python.exe benchmarks/benchmark_redaction.py
cd ts && npm ci && npm test
```
