"""Validation helpers for parsed KYC documents."""

from __future__ import annotations

from datetime import date
from typing import Optional


class DocumentValidator:
    """Encapsulates simple validation rules for MVP KYC checks."""

    def validate(self, structured_data: dict[str, Optional[object]]) -> dict[str, Optional[bool]]:
        expiration_date = structured_data.get("expiration_date")
        if isinstance(expiration_date, date):
            document_expired = expiration_date < date.today()
        else:
            document_expired = None

        has_name = bool(structured_data.get("name"))
        has_dob = isinstance(structured_data.get("dob"), date)

        issuing_state = structured_data.get("issuing_state")
        issuing_state_valid: Optional[bool]
        if issuing_state is None:
            issuing_state_valid = None
        else:
            issuing_state_valid = isinstance(issuing_state, str) and len(issuing_state) == 2

        return {
            "document_expired": document_expired,
            "name_and_dob_legible": has_name and has_dob if has_name or has_dob else None,
            "issuing_state_valid": issuing_state_valid,
        }
