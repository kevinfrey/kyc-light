from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def read_fixture(name: str) -> bytes:
    return (Path(__file__).parent / "data" / name).read_bytes()


def test_verify_identity_success():
    response = client.post(
        "/kyc/verify",
        files={"front": ("front-id.txt", read_fixture("front-id.txt"), "text/plain")},
    )

    assert response.status_code == 200
    payload = response.json()

    assert payload["structured_data"]["name"] == "Jane M Doe"
    assert payload["structured_data"]["license_number"] == "D1234567"
    assert payload["validation_flags"]["document_expired"] is False
    assert payload["validation_flags"]["issuing_state_valid"] is True


def test_verify_identity_missing_front_document():
    response = client.post("/kyc/verify")
    assert response.status_code == 422
