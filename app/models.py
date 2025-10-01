from datetime import date
from typing import Optional

from pydantic import BaseModel, Field


class StructuredData(BaseModel):
    name: Optional[str] = Field(None, description="Full legal name extracted from the ID")
    dob: Optional[date] = Field(None, description="Date of birth")
    address: Optional[str] = Field(None, description="Mailing address printed on the ID")
    license_number: Optional[str] = Field(None, description="Government-issued ID or license number")
    expiration_date: Optional[date] = Field(None, description="Expiration date of the presented ID")


class ValidationFlags(BaseModel):
    document_expired: Optional[bool] = Field(None, description="True if the ID appears to be expired")
    name_and_dob_legible: Optional[bool] = Field(None, description="True when both the name and DOB were parsed")
    issuing_state_valid: Optional[bool] = Field(None, description="True if the issuing state appears valid")


class VerificationResponse(BaseModel):
    structured_data: StructuredData
    validation_flags: ValidationFlags
    notes: list[str] = Field(default_factory=list)
