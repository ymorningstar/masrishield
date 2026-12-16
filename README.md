# masrishield

**Find and reversibly redact Egyptian national IDs, mobiles, IBANs, cards, and emails in Arabic or English text — deterministically, in well under two milliseconds.**

![License: MIT](https://img.shields.io/badge/license-MIT-success)
![CI](https://github.com/ymorningstar/masrishield/actions/workflows/ci.yml/badge.svg)
![Python 3.12+](https://img.shields.io/badge/python-3.12%20%7C%203.13-success)
![TypeScript parity](https://img.shields.io/badge/TypeScript-parity-success)
![Local](https://img.shields.io/badge/local--first-no%20network-success)

![Live Demo](docs/demo.gif)

*Recorded from the real CLI: five identifiers detected in a bilingual support message, then redacted with a token map for exact restore.*

Support inboxes, call-centre notes, and CRM exports are full of identifiers that should not travel to a model provider, a vendor, or a junior analyst's laptop. The usual redaction tools assume Latin digits and Western formats; Egyptian messages arrive with `٠١٠١٢٣٤٥٦٧٨`, national IDs are 14 digits with a birth date and governorate baked into them, and IBANs are 29 characters of mod-97 arithmetic. masrishield reads both scripts, validates structure, and replaces each match with a numbered token you can restore exactly.

## What counts as an identity here

| Kind | Detection rule | Rejected when |
| --- | --- | --- |
| `national_id` | 14 digits starting with `2` (1900s) or `3` (2000s); valid Gregorian birth date; governorate code from Egypt's official list | impossible date, unknown century, governorate outside the code set |
| `mobile` | local `01[0125]XXXXXXXX` or `+20 …`, with optional spaces/hyphens | prefix outside 010/011/012/015, wrong length |
| `iban` | `EG` + 2 check digits + 25 BBAN (29 chars), or `SA` + 2 + 20 (24 chars), ISO 13616 mod-97 | bad checksum, wrong country length |
| `card` | 13–19 digits, Luhn-valid | failed Luhn, or overlaps an already-detected national ID |
| `email` | standard local@domain.tld shape | missing dot in domain |

An Egyptian national ID encodes a century digit, six birth-date digits, two governorate digits, four sequence digits, and one check digit. The check-digit algorithm is not published by the Egyptian government, so masrishield validates everything it can prove — century, real calendar date, known governorate — and deliberately does not pretend to verify the last digit. False positives caused by a made-up checksum would be worse than an honest boundary.

Saudi VAT numbers are **not** part of this tool; they live in [fatoraguard-ar](https://github.com/ymorningstar/fatoraguard-ar).

## Arabic, Persian, and Franco input

- Arabic-Indic `٠`–`٩` and Extended/Persian `۰`–`۹` digits normalize to ASCII before matching, with an index map back to the original character positions.
- Arabic decimal `٫`, thousands `٬`, and comma `،` normalize before contextual parsing.
- Bidi control characters (`‎`, `‏`, `؜`, isolates) are removed from the matching view but never from the original text.
- NFKC compatibility normalization handles full-width digits and presentation forms.
- Franco-Arabic chat input already uses ASCII digits, so `01012345678` is detected without transliteration. Arabizi letter substitutions (`3`, `7`, `2` as letters) are deliberately not folded — changing letters would corrupt names, and names are not what this tool redacts.

The original spans are preserved. `redact()` slices the *original* string at mapped offsets, so the output keeps the customer's actual punctuation, diacritics, and RTL marks outside the replaced identifiers.

## Reversible by design

```python
from masrishield import redact, restore

result = redact("موبايل ٠١٠١٢٣٤٥٦٧٨ وإيميل a.hassan@example.com")
result.text
# 'موبايل [[MS-MOB-1]] وإيميل [[MS-EMAIL-1]]'
restore(result.text, result.tokens) == original  # exact bytes
```

Every placeholder is typed and numbered (`NID`, `MOB`, `IBAN`, `CARD`, `EMAIL`). The token map contains the original substrings, so it is itself sensitive: write it to an access-controlled location, not into the redacted document's folder. If a prefix already appears in the source (`[[MS-…]]`), the redactor appends `X` until the prefix is collision-free. `restore` replaces longest placeholders first; `scrub_placeholders()` neutralizes leftovers when the map is lost.

## Same rules, two runtimes

The Python package and the TypeScript mirror in `ts/` share `fixtures/parity.json`: six real mixed-script cases with expected entity lists, redacted text, and token maps. Both test suites assert the exact same outputs, so a regex change on one side cannot silently drift from the other.

```text
fixtures/parity.json   shared expected results (Arabic + English cases)
src/masrishield/       Python detectors, normalization, redactor, CLI
ts/src/index.ts        TypeScript mirror (no runtime dependencies)
tests/                 24 pytest cases
ts/tests/              8 vitest cases, including the parity fixture
```

## Run it

Python 3.12+; no runtime dependencies.

Windows PowerShell:

```powershell
git clone https://github.com/ymorningstar/masrishield.git
cd masrishield
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[dev]"
.venv\Scripts\masrishield.exe scan examples/messages.txt
```

macOS / Linux:

```bash
git clone https://github.com/ymorningstar/masrishield.git
cd masrishield
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
.venv/bin/masrishield scan examples/messages.txt
```

Node 22+ for the parity package:

```bash
cd ts
npm ci
npm test
npm run build
```

Docker:

```bash
docker build -t masrishield .
docker run --rm -v "$PWD/examples:/app/examples" masrishield scan examples/messages.txt
```

**Windows without Python:** tagged builds publish
`masrishield-<version>-windows-x64.exe` under
[Releases](https://github.com/ymorningstar/masrishield/releases/latest). It is a
PyInstaller one-file CLI with the Python runtime embedded; the redactor itself stays in
the standard library. It is not an installer and it is unsigned, so SmartScreen may warn
once. The tag workflow redacts and restores the shipped Arabic fixture from the exe before
publishing. Verify the download against `SHA256SUMS.txt`.

### CLI surface

```text
masrishield scan FILE... [--json]              # report entities; exit 1 when anything is found
masrishield redact FILE [--out PATH|-]         # write redacted text
                    [--tokens tokens.json]     # write the exact restore map
                    [--json] [--prefix MS]
masrishield restore FILE --tokens tokens.json  # exact reconstruction
                    [--out PATH|-] [--scrub-leftovers]
masrishield --version
```

Real scanner output from the shipped example:

```text
examples/messages.txt: 5 entit(ies) in 0.372 ms
  national_id  29801011234567
  mobile       01012345678
  email        a.hassan@example.com
  card         4111111111111111
  iban         EG801234567890123456789012345
```

The scanner exits `1` when it finds PII. That makes it usable as a pre-commit or CI gate; `redact` and `restore` return `0` on success and `2` on bad input.

## Where teams use it

### 1. A pre-model gate for support notes

Pipe a ticket's text through `masrishield redact --out -` before sending it to an LLM. Keep the token JSON in the ticket audit log; if the model's answer needs to name the customer, restore the placeholders locally. The model never sees the identifier, and the support agent still gets a useful reply.

### 2. A data-quality sweep before a CRM import

Run `scan --json` over an export folder. The counts tell you which columns actually contain unstructured PII before you build a schema: 412 mobiles and 88 national IDs in a "notes" field is a finding, not a migration detail. Because the scanner is structural, invalid test data (`29802301234567`, impossible 30 February) does not create noise.

### 3. A bilingual red-team fixture for your own redactor

The parity fixture is a small corpus of tricky cases: Arabic-Indic digits, a country-code mobile with spaces, a spaced EG IBAN, a valid Luhn card, an invalid Luhn card, and a clean string. Point your own detector at it and compare entity spans — it is a concrete regression suite rather than a blog-post heuristic.

### 4. Exact restore for analytics

Redact an entire export into a working copy, run grouping or counts on placeholders, then restore the rows that matter. Because placeholders are unique per occurrence, counts on `[[MS-MOB-1]]` and `[[MS-MOB-2]]` do not collapse distinct customers; the mapping holds the distinction.

## Architecture

```mermaid
flowchart LR
  T[Original Arabic / English text] --> N[NFKC + digit + separator normalization]
  N --> M[Index map back to original]
  M --> D[Structural detectors]
  D --> V{Validators}
  V -->|national ID / mobile / IBAN / Luhn / email| E[Entities with original spans]
  E --> P[Typed numbered placeholders]
  P --> R[Redacted text]
  P --> K[Token map]
  K --> X[Exact restore]
```

```text
src/masrishield/
  normalize.py   NFKC, Arabic/Persian digits, separators, bidi, index map
  detectors.py   national ID, mobile, IBAN mod-97, Luhn card, email, overlap rules
  redactor.py    typed placeholders, collision-safe prefix, restore, scrub
  cli.py         scan / redact / restore with exit codes
tests/           24 pytest cases
ts/src/index.ts  TypeScript mirror of normalization, detectors, and redactor
ts/tests/        vitest parity + validator tests
fixtures/
  parity.json    shared expected outputs for both runtimes
examples/
  messages.txt   bilingual message with five identifiers
  records.json   three channel records for batch scanning
benchmarks/
  benchmark_redaction.py  redact+restore timing, 2,000 runs
  RESULTS.md              measured environment and percentiles
```

## Measured latency

197-character bilingual message, five entities, `redact()` plus `restore()`, 2,000 runs after 20 warm-ups, Windows 11 / Python 3.14:

| Statistic | Time |
| --- | --- |
| Median | **0.168 ms** |
| p95 | 0.226 ms |
| p99 | 0.377 ms |
| Max | 1.414 ms |
| Mean | 0.181 ms |

That is comfortably inside the sub-2ms requirement, even at the slowest observed run. The test suite runs in about 0.2 seconds; the TypeScript suite in about 0.3 seconds. Full details in [`benchmarks/RESULTS.md`](benchmarks/RESULTS.md).

## Honest limits

- **No name detection.** Arabic names are not reliably separable from ordinary words without a model or a gazetteer, and this project refuses to fake that. It redacts identifiers with provable structure.
- **National ID check digit is not verified.** The Egyptian government does not publish the algorithm. Century, date, and governorate are verified; the final digit is not.
- **Egyptian mobiles only.** `+20` and local `01x` forms. Other countries' numbers are left alone rather than guessed at.
- **IBAN only for Egypt and Saudi Arabia.** Other country lengths are not accepted by the validator, even if they are valid IBANs elsewhere.
- **Card detection is Luhn + length.** It is not a BIN database and does not claim to identify the issuer. A 16-digit non-card number that happens to pass Luhn can be redacted; overlap with a valid national ID is resolved in favor of the ID.
- **The token map is sensitive.** Redaction is reversible by design. Store the map separately and protect it like the original data.
- **No file-format walkers.** The CLI reads UTF-8 text/JSON as text; it does not parse DOCX, PDF, or images. Feed it extracted text.
- **No ML, no network.** Every decision is a regex plus arithmetic (dates, mod-97, Luhn). That is the point.

## Verify it yourself

```bash
python -m pytest
ruff check .
ruff format --check .
mypy src
cd ts && npm ci && npm test && npm run build
cd .. && python benchmarks/benchmark_redaction.py
```

The Python suite covers Arabic digit normalization, each validator's accept/reject boundaries, span mapping in RTL text, placeholder collisions, restore exactness, and CLI exit codes. The TypeScript suite runs the shared fixture, so both runtimes must agree before CI can pass.

## License

MIT © Youssif Abdelfattah
