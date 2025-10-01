from fastapi import APIRouter, File, HTTPException, UploadFile

from .models import StructuredData, ValidationFlags, VerificationResponse
from .services.extraction import extract_structured_data
from .services.validation import DocumentValidator

router = APIRouter()


async def _read_upload(upload: UploadFile | None) -> tuple[bytes | None, str | None]:
    if upload is None:
        return None, None
    payload = await upload.read()
    return (payload or None, upload.content_type)


@router.post("/kyc/verify", response_model=VerificationResponse)
async def verify_identity(
    front: UploadFile = File(..., description="Front of the ID (required)"),
    back: UploadFile | None = File(None, description="Back of the ID (optional)"),
    selfie: UploadFile | None = File(None, description="Selfie image (optional)"),
) -> VerificationResponse:
    front_payload, front_type = await _read_upload(front)
    back_payload, back_type = await _read_upload(back)
    selfie_payload, selfie_type = await _read_upload(selfie)

    if front_payload is None:
        raise HTTPException(status_code=400, detail="Front document is required")

    structured = extract_structured_data(front_payload, content_type=front_type)

    validator = DocumentValidator()
    flags = validator.validate(structured)

    notes: list[str] = []
    if back_payload is not None:
        notes.append("Back document received (currently unused in MVP parsing).")
    if selfie_payload is not None:
        notes.append("Selfie received (liveness checks not yet implemented).")
    if structured["name"] is None:
        notes.append("Name could not be extracted from the document.")

    structured_model = StructuredData.model_validate(structured)
    flags_model = ValidationFlags.model_validate(flags)

    return VerificationResponse(
        structured_data=structured_model,
        validation_flags=flags_model,
        notes=notes,
    )
