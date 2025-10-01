from fastapi import APIRouter, File, UploadFile

from .models import StructuredData, ValidationFlags, VerificationResponse
from .services.extraction import extract_structured_data
from .services.validation import DocumentValidator

router = APIRouter()


async def _read_upload(upload: UploadFile | None) -> bytes | None:
    if upload is None:
        return None
    payload = await upload.read()
    return payload or None


@router.post("/kyc/verify", response_model=VerificationResponse)
async def verify_identity(
    front: UploadFile = File(..., description="Front of the ID (required)"),
    back: UploadFile | None = File(None, description="Back of the ID (optional)"),
    selfie: UploadFile | None = File(None, description="Selfie image (optional)"),
) -> VerificationResponse:
    front_payload = await _read_upload(front)
    back_payload = await _read_upload(back)
    selfie_payload = await _read_upload(selfie)

    structured = extract_structured_data(front_payload)

    validator = DocumentValidator()
    flags = validator.validate(structured)

    notes: list[str] = []
    if front_payload is None:
        notes.append("Front document missing; cannot perform extraction.")
    if back_payload is not None:
        notes.append("Back document received (currently unused in MVP parsing).")
    if selfie_payload is not None:
        notes.append("Selfie received (liveness checks not yet implemented).")

    structured_model = StructuredData.model_validate(structured)
    flags_model = ValidationFlags.model_validate(flags)

    return VerificationResponse(
        structured_data=structured_model,
        validation_flags=flags_model,
        notes=notes,
    )
