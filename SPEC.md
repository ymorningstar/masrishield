# SPEC — masrishield

**Deterministic Egyptian PII detection and reversible redaction, with byte-identical Python
and TypeScript results.**

## Detection contract

| Kind | Structural rule | Notes |
| --- | --- | --- |
| national_id | `[23]\d{13}`, valid DOI (YYMMDD under century 19/20), governorate in the official set | Check digit is not verifiable; not claimed |
| mobile | optional `+20`/`0`, prefix `10/11/12/15`, 8 more digits; separators allowed | Canonical form is `01XXXXXXXXX` |
| iban | EG 29 chars or SA 24 chars, mod-97 == 1, check digits numeric | Spaces every four chars tolerated |
| card | 13–19 digits, Luhn valid | Skipped when overlapping a national ID |
| email | `local@domain.tld` | Lowercased value, original span preserved |

Entities are resolved left-to-right. A later match that overlaps an accepted entity is
discarded. Detection runs on normalized text and maps every output character back to its
original index, so the redacted document retains original punctuation and RTL marks.

## Normalization

1. Bidi controls removed from the matching view.
2. Arabic-Indic and Extended Arabic-Indic digits → ASCII.
3. `٫` → `.`, `٬`/`،` → `,`, Unicode minus → `-`.
4. NFKC per character, with a one-character-to-many mapping retained.
5. Franco-Arabic input is accepted as-is; digits are already ASCII. No letter
   transliteration is performed.

## Redaction

- Placeholder: `[[<prefix>-<TYPE>-<n>]]`, per-type counters starting at 1.
- Types: `NID`, `MOB`, `IBAN`, `CARD`, `EMAIL`.
- If the source already contains the placeholder prefix, `X` is appended until it is unique.
- `restore(text, tokens)` performs exact literal replacement, longest placeholders first.
- `scrub_placeholders(text)` replaces any leftover placeholder with `[[MS-REDACTED]]`.
- The token map stores original substrings and is classified as sensitive.

## Python / TypeScript parity

`fixtures/parity.json` is the contract. Six cases cover both scripts, spacing variants,
valid and invalid Luhn, invalid dates, and clean text. Each case records the entity list,
the redacted text, and the token map. Both test suites assert exact equality, including
character offsets.

## CLI exit codes

- `scan`: `0` no entities, `1` entities found, `2` unreadable input.
- `redact` / `restore`: `0` success, `2` bad invocation or file.
- `--json` emits the full machine-readable result on stdout.

## Performance target

Redaction plus restore on a 197-character bilingual message must stay under 2 ms. The
benchmark records median, p95, p99, and max over 2,000 runs; the measured median is
0.168 ms and the observed max is 1.414 ms on the documented machine.

## Non-goals

- No name, address, or free-text NLP detection; no model is used.
- No national-ID check-digit verification (algorithm is not published).
- No non-Egyptian mobile formats, no IBANs outside EG/SA.
- No DOCX/PDF/image parsing; the CLI consumes UTF-8 text.
- No persistence, accounts, or network calls.
