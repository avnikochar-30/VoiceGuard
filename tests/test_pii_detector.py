
from voiceguard.models import Speaker
from voiceguard.detection.pii_detector import detect_pii


def test_detects_email():
    matches = detect_pii(
        "Contact me at avni@example.com",
        Speaker.CUSTOMER,
    )

    assert len(matches) == 1
    assert matches[0].category == "EMAIL"


def test_detects_indian_phone_number():
    matches = detect_pii(
        "My number is 9876543210",
        Speaker.CUSTOMER,
    )

    assert len(matches) == 1
    assert matches[0].category == "PHONE"


def test_detects_pan():
    matches = detect_pii(
        "My PAN is ABCDE1234F",
        Speaker.CUSTOMER,
    )

    assert len(matches) == 1
    assert matches[0].category == "PAN"


def test_detects_aadhaar_like_number():
    matches = detect_pii(
        "Number: 1234 5678 9012",
        Speaker.CUSTOMER,
    )

    assert len(matches) == 1
    assert matches[0].category == "AADHAAR_LIKE"


def test_preserves_speaker_identity():
    matches = detect_pii(
        "Your number is 9876543210",
        Speaker.AGENT,
    )

    assert matches[0].speaker == Speaker.AGENT


def test_no_pii_returns_empty_list():
    matches = detect_pii(
        "Hello, how can I help you?",
        Speaker.CUSTOMER,
    )

    assert matches == []
