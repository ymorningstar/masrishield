from masrishield.detectors import (
    canonical_mobile,
    detect,
    egypt_national_id_valid,
    iban_valid,
    luhn_valid,
    mobile_valid,
)

EG_IBAN = "EG801234567890123456789012345"
SA_IBAN = "SA2612345678901234567890"


def kinds(text: str) -> list[str]:
    return [entity.kind for entity in detect(text)]


def test_valid_national_id() -> None:
    assert egypt_national_id_valid("29801011234567")
    assert egypt_national_id_valid("30101011234567")


def test_national_id_rejects_bad_date_and_century() -> None:
    assert not egypt_national_id_valid("29802301234567")  # 23 February -> invalid day
    assert not egypt_national_id_valid("19801011234567")  # century digit 1
    assert not egypt_national_id_valid("2980101123456")  # 13 digits


def test_detect_national_id_inside_arabic_text() -> None:
    entities = detect("رقم البطاقة ٢٩٨٠١٠١١٢٣٤٥٦٧ شكراً")
    assert [entity.kind for entity in entities] == ["national_id"]
    assert entities[0].value == "29801011234567"


def test_mobile_accepts_local_and_country_code_forms() -> None:
    assert mobile_valid("01012345678")
    assert mobile_valid("+20 101 234 5678")
    assert mobile_valid("٠١٠١٢٣٤٥٦٧٨")
    assert not mobile_valid("01312345678")
    assert canonical_mobile("+20 101 234 5678") == "01012345678"


def test_detect_both_mobiles_and_keep_original_spans() -> None:
    text = "اتصل على ٠١٠١٢٣٤٥٦٧٨ أو +20 101 234 5678."
    entities = detect(text)
    assert [entity.kind for entity in entities] == ["mobile", "mobile"]
    assert text[entities[0].start : entities[0].end] == "٠١٠١٢٣٤٥٦٧٨"
    assert text[entities[1].start : entities[1].end] == "+20 101 234 5678"


def test_iban_mod97_and_shapes() -> None:
    assert iban_valid(EG_IBAN)
    assert iban_valid(f"{EG_IBAN[:4]} {EG_IBAN[4:]}")
    assert iban_valid(SA_IBAN)
    assert not iban_valid("EG811234567890123456789012345")
    assert not iban_valid("SA261234567890123456789")


def test_detect_ibans_with_or_without_spaces() -> None:
    spaced = "EG80 1234 5678 9012 3456 7890 12345"
    entities = detect(f"IBAN {EG_IBAN} و {spaced}")
    assert [entity.kind for entity in entities] == ["iban", "iban"]
    assert entities[0].value == EG_IBAN
    assert entities[1].value == EG_IBAN


def test_luhn_cards_and_overlap_priority() -> None:
    assert luhn_valid("4111111111111111")
    assert not luhn_valid("4111111111111112")
    text = "card 4111 1111 1111 1111 after ID 29801011234567"
    entities = detect(text)
    assert [entity.kind for entity in entities] == ["card", "national_id"]
    assert entities[0].value == "4111111111111111"


def test_invalid_values_are_not_redacted() -> None:
    assert kinds("ID 29802301234567 and card 4111 1111 1111 1112") == []


def test_email_is_detected_and_lowercased() -> None:
    entities = detect("Mail A.Hassan@Example.COM now")
    assert [entity.kind for entity in entities] == ["email"]
    assert entities[0].value == "a.hassan@example.com"


def test_overlapping_detections_keep_one_entity() -> None:
    entities = detect("Tel 01012345678 / 01012345678")
    assert len(entities) == 2
    assert all(entity.kind == "mobile" for entity in entities)
