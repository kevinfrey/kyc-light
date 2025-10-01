from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def read_fixture(name: str) -> bytes:
    return (Path(__file__).parent / "data" / name).read_bytes()


def _tesseract_available() -> bool:
    try:
        import pytesseract

        pytesseract.get_tesseract_version()
    except Exception:  # pragma: no cover - best-effort check
        return False
    return True


@pytest.mark.skipif(not _tesseract_available(), reason="Tesseract OCR not available")
def test_verify_identity_success_png():
    response = client.post(
        "/kyc/verify",
        files={
            "front": (
                "license-jane-front.png",
                read_fixture("license-jane-front.png"),
                "image/png",
            )
        },
    )

    assert response.status_code == 200
    payload = response.json()

    assert payload["structured_data"]["name"] == "Jane M Doe"
    assert payload["structured_data"]["license_number"] == "D1234567"
    assert payload["structured_data"]["expiration_date"] == "2030-05-01"
    assert payload["validation_flags"]["document_expired"] is False
    assert payload["validation_flags"]["issuing_state_valid"] is True


@pytest.mark.skipif(not _tesseract_available(), reason="Tesseract OCR not available")
def test_verify_identity_alberta_png():
    response = client.post(
        "/kyc/verify",
        files={
            "front": (
                "DL-Alberta-front-600x395.png",
                read_fixture("DL-Alberta-front-600x395.png"),
                "image/png",
            )
        },
    )

    assert response.status_code == 200
    payload = response.json()

    assert payload["structured_data"]["name"] == "Kayla Rose MCCORMICK"
    assert payload["structured_data"]["license_number"] == "161920-495"
    assert payload["structured_data"]["expiration_date"] == "2025-06-27"
    assert payload["validation_flags"]["issuing_state_valid"] is True


def test_verify_identity_with_text_fixture():
    response = client.post(
        "/kyc/verify",
        files={
            "front": (
                "front-id.txt",
                read_fixture("front-id.txt"),
                "text/plain",
            )
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["structured_data"]["name"] == "Jane M Doe"


def test_verify_identity_missing_front_document():
    response = client.post("/kyc/verify")
    assert response.status_code == 422
