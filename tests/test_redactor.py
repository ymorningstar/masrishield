from masrishield.redactor import placeholder_pattern, redact, restore, scrub_placeholders

TEXT = "اتصل على ٠١٠١٢٣٤٥٦٧٨ أو 01098765432، البطاقة 4111 1111 1111 1111 وa.hassan@example.com"


def test_redact_replaces_every_entity_and_restore_is_exact() -> None:
    result = redact(TEXT)
    assert result.found == 4
    assert result.text != TEXT
    assert "01098765432" not in result.text
    assert "4111" not in result.text
    assert "a.hassan@example.com" not in result.text
    assert restore(result.text, result.tokens) == TEXT


def test_placeholders_are_typed_and_numbered() -> None:
    result = redact(TEXT)
    placeholders = [token.placeholder for token in result.tokens]
    assert "[[MS-MOB-1]]" in placeholders
    assert "[[MS-MOB-2]]" in placeholders
    assert "[[MS-CARD-1]]" in placeholders
    assert "[[MS-EMAIL-1]]" in placeholders
    assert len(set(placeholders)) == len(placeholders)


def test_counts_and_elapsed_are_truthful() -> None:
    result = redact("mail one@example.com and 01012345678")
    assert result.counts() == {"email": 1, "mobile": 1}
    assert result.elapsed_ms >= 0


def test_prefix_collision_is_escaped() -> None:
    text = "text [[MS-MOB-1]] then 01012345678"
    result = redact(text, prefix="MS")
    assert "[[MSX-MOB-1]]" in result.text
    assert restore(result.text, result.tokens) == text


def test_restore_with_wrong_token_map_leaves_placeholder() -> None:
    result = redact("01012345678")
    assert restore(result.text, []) == result.text
    assert scrub_placeholders(result.text) == "[[MS-REDACTED]]"


def test_placeholder_pattern_matches_numbered_tokens() -> None:
    pattern = placeholder_pattern("MS")
    assert pattern.search("[[MS-NID-12]]")
    assert not pattern.search("[[OTHER-NID-12]]")


def test_redact_is_deterministic_for_the_same_input() -> None:
    first = redact(TEXT, measure=False)
    second = redact(TEXT, measure=False)
    assert first.text == second.text
    assert first.entities == second.entities
