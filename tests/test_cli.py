import json
from pathlib import Path

from masrishield.cli import main


def test_scan_json_reports_entities(tmp_path: Path, capsys) -> None:
    source = tmp_path / "message.txt"
    source.write_text("ID 29801011234567, mail a.hassan@example.com", encoding="utf-8")
    code = main(["scan", str(source), "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert code == 1
    assert payload["found"] == 2
    assert payload["files"][0]["counts"] == {"email": 1, "national_id": 1}


def test_scan_clean_file_returns_zero(tmp_path: Path, capsys) -> None:
    source = tmp_path / "clean.txt"
    source.write_text("no identifiers here", encoding="utf-8")
    code = main(["scan", str(source)])
    assert code == 0
    assert "0 entit" in capsys.readouterr().out


def test_redact_and_restore_round_trip(tmp_path: Path, capsys) -> None:
    source = tmp_path / "message.txt"
    source.write_text("Call 01012345678 or mail a@example.com", encoding="utf-8")
    redacted = tmp_path / "redacted.txt"
    tokens = tmp_path / "tokens.json"
    assert main(["redact", str(source), "--out", str(redacted), "--tokens", str(tokens)]) == 0
    assert "01012345678" not in redacted.read_text(encoding="utf-8")
    restored = tmp_path / "restored.txt"
    assert main(["restore", str(redacted), "--tokens", str(tokens), "--out", str(restored)]) == 0
    assert restored.read_text(encoding="utf-8") == source.read_text(encoding="utf-8")


def test_redact_json_includes_tokens(tmp_path: Path, capsys) -> None:
    source = tmp_path / "message.txt"
    source.write_text("01012345678", encoding="utf-8")
    assert main(["redact", str(source), "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["counts"] == {"mobile": 1}
    assert payload["tokens"][0]["type"] == "mobile"


def test_missing_file_returns_two(capsys) -> None:
    assert main(["scan", "does-not-exist.txt"]) == 2
    assert "error:" in capsys.readouterr().err


def test_scan_spans_are_original_character_offsets(tmp_path: Path, capsys) -> None:
    source = tmp_path / "note.txt"
    source.write_text("x 01012345678 y", encoding="utf-8")
    assert main(["scan", str(source), "--spans"]) == 1
    output = capsys.readouterr().out
    assert "mobile       01012345678 [2:13]" in output
