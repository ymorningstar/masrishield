"""Command-line interface for scan, redact, and restore."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import __version__
from .redactor import Token, redact, restore, scrub_placeholders


def _read(path: str) -> str:
    return sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")


def _write(path: str, text: str) -> None:
    if path == "-":
        sys.stdout.write(text)
    else:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")


def _tokens_from_file(path: str) -> list[Token]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    records = payload["tokens"] if isinstance(payload, dict) else payload
    return [Token(str(item["placeholder"]), str(item["type"]), str(item["original"])) for item in records]


def _run_scan(args: argparse.Namespace) -> int:
    found = 0
    outputs: list[dict[str, Any]] = []
    for path in args.files:
        result = redact(_read(path), measure=True)
        found += result.found
        outputs.append(
            {
                "source": path,
                "counts": result.counts(),
                "entities": [e.as_dict() for e in result.entities],
                "elapsed_ms": result.elapsed_ms,
            }
        )
    if args.json:
        print(json.dumps({"found": found, "files": outputs}, ensure_ascii=False, indent=2))
    else:
        for item in outputs:
            print(f"{item['source']}: {len(item['entities'])} entit(ies) in {item['elapsed_ms']:.3f} ms")
            for entity in item["entities"]:
                span = f" [{entity['start']}:{entity['end']}]" if args.spans else ""
                print(f"  {entity['type']:<12} {entity['value']}{span}")
    return 1 if found else 0


def _run_redact(args: argparse.Namespace) -> int:
    source = _read(args.file)
    result = redact(source, prefix=args.prefix)
    if args.json:
        print(json.dumps(result.as_dict(), ensure_ascii=False, indent=2))
    else:
        _write(args.out, result.text)
    if args.tokens:
        payload = {"prefix": args.prefix, "tokens": [token.as_dict() for token in result.tokens]}
        Path(args.tokens).parent.mkdir(parents=True, exist_ok=True)
        Path(args.tokens).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    if not args.json and args.out != "-":
        print(f"{result.found} entit(ies) redacted to {args.out}", file=sys.stderr)
    return 0


def _run_restore(args: argparse.Namespace) -> int:
    text = _read(args.file)
    tokens = _tokens_from_file(args.tokens)
    restored = restore(text, tokens)
    if args.scrub_leftovers:
        restored = scrub_placeholders(restored)
    _write(args.out, restored)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="masrishield",
        description="Detect and redact Egyptian PII in Arabic or English text.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    scan = sub.add_parser("scan", help="report PII entities without changing the text")
    scan.add_argument("files", nargs="+")
    scan.add_argument("--json", action="store_true")
    scan.add_argument("--spans", action="store_true", help="print original start:end offsets")
    scan.set_defaults(func=_run_scan)

    redact_cmd = sub.add_parser("redact", help="write a reversible redacted copy")
    redact_cmd.add_argument("file")
    redact_cmd.add_argument("--out", default="-")
    redact_cmd.add_argument("--tokens", help="write the token map JSON here")
    redact_cmd.add_argument("--json", action="store_true", help="print the full result instead of text")
    redact_cmd.add_argument("--prefix", default="MS")
    redact_cmd.set_defaults(func=_run_redact)

    restore_cmd = sub.add_parser("restore", help="restore a redacted copy from its token map")
    restore_cmd.add_argument("file")
    restore_cmd.add_argument("--tokens", required=True)
    restore_cmd.add_argument("--out", default="-")
    restore_cmd.add_argument("--scrub-leftovers", action="store_true")
    restore_cmd.set_defaults(func=_run_restore)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
