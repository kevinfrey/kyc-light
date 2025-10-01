"""Utilities for parsing coarse structured data out of uploaded ID scans.

The implementation intentionally keeps things simple so it can run in a
self-contained MVP without external OCR dependencies. The extractor assumes
text-based uploads (e.g. mock ID text dumps) while providing clear extension
points for integrating a real OCR pipeline later.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional
import re


_STATE_CODE_PATTERN = re.compile(r"\b([A-Z]{2})\b")
_FIELD_PATTERNS = {
    "name": re.compile(r"^name\s*[:|-]\s*(?P<value>.+)$", re.IGNORECASE | re.MULTILINE),
    "dob": re.compile(r"^dob\s*[:|-]\s*(?P<value>.+)$", re.IGNORECASE | re.MULTILINE),
    "address": re.compile(r"^address\s*[:|-]\s*(?P<value>.+)$", re.IGNORECASE | re.MULTILINE),
    "license_number": re.compile(
        r"^(license number|id number|dl#)\s*[:|-]\s*(?P<value>[A-Z0-9-]+)$",
        re.IGNORECASE | re.MULTILINE,
    ),
    "expiration_date": re.compile(
        r"^(expiration date|expires|exp)\s*[:|-]\s*(?P<value>.+)$",
        re.IGNORECASE | re.MULTILINE,
    ),
}

_US_STATE_CODES = {
    "AL",
    "AK",
    "AZ",
    "AR",
    "CA",
    "CO",
    "CT",
    "DE",
    "FL",
    "GA",
    "HI",
    "ID",
    "IL",
    "IN",
    "IA",
    "KS",
    "KY",
    "LA",
    "ME",
    "MD",
    "MA",
    "MI",
    "MN",
    "MS",
    "MO",
    "MT",
    "NE",
    "NV",
    "NH",
    "NJ",
    "NM",
    "NY",
    "NC",
    "ND",
    "OH",
    "OK",
    "OR",
    "PA",
    "RI",
    "SC",
    "SD",
    "TN",
    "TX",
    "UT",
    "VT",
    "VA",
    "WA",
    "WV",
    "WI",
    "WY",
}


def _parse_date(value: Optional[str]) -> Optional[date]:
    if not value:
        return None

    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d-%b-%Y", "%m-%d-%Y"):
        try:
            return datetime.strptime(value.strip(), fmt).date()
        except ValueError:
            continue
    return None


def _decode_payload(payload: Optional[bytes]) -> str:
    if not payload:
        return ""
    try:
        return payload.decode("utf-8")
    except UnicodeDecodeError:
        return payload.decode("latin-1", errors="ignore")


def _extract_state_from_address(address: Optional[str]) -> Optional[str]:
    if not address:
        return None
    matches = _STATE_CODE_PATTERN.findall(address.upper())
    for match in matches:
        if match in _US_STATE_CODES:
            return match
    return None


def extract_structured_data(front_document: Optional[bytes]) -> dict[str, Optional[object]]:
    """Parse coarse structured fields from the provided front document bytes."""
    text_blob = _decode_payload(front_document)

    extracted: dict[str, Optional[object]] = {
        "name": None,
        "dob": None,
        "address": None,
        "license_number": None,
        "expiration_date": None,
        "issuing_state": None,
    }

    for field, pattern in _FIELD_PATTERNS.items():
        match = pattern.search(text_blob)
        if match:
            extracted[field] = match.group("value").strip()

    extracted["dob"] = _parse_date(extracted["dob"])  # type: ignore[arg-type]
    extracted["expiration_date"] = _parse_date(extracted["expiration_date"])  # type: ignore[arg-type]

    if isinstance(extracted["address"], str):
        extracted["issuing_state"] = _extract_state_from_address(extracted["address"])

    return extracted
