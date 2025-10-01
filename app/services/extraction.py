"""Utilities for parsing structured data out of uploaded ID scans."""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional
import re

from .ocr import run_ocr


_STATE_CODE_PATTERN = re.compile(r"\b([A-Z]{2})\b")
_FIELD_PATTERNS = {
    "name": re.compile(r"^name\s*[:|-]\s*(?P<value>.+)$", re.IGNORECASE | re.MULTILINE),
    "dob": re.compile(r"^dob\s*[:|-]\s*(?P<value>.+)$", re.IGNORECASE | re.MULTILINE),
    "address": re.compile(r"^address\s*[:|-]\s*(?P<value>.+)$", re.IGNORECASE | re.MULTILINE),
    "license_number": re.compile(
        r"^(license number|id number|dl#|id#)\s*[:|-]\s*(?P<value>[A-Z0-9-]+)$",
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

_TEXTUAL_MIME_PREFIXES = ("text/", "application/json", "application/xml")
_IMAGE_MIME_PREFIXES = ("image/",)
_NEXT_LINE_FIELD_PREFIXES = ("name", "dob", "license", "id", "expiration", "expires", "exp")


def _parse_date(value: Optional[str]) -> Optional[date]:
    if not value:
        return None

    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d-%b-%Y", "%m-%d-%Y"):
        try:
            return datetime.strptime(value.strip(), fmt).date()
        except ValueError:
            continue
    return None


def _decode_text_payload(payload: bytes) -> str:
    for encoding in ("utf-8", "latin-1"):
        try:
            return payload.decode(encoding)
        except UnicodeDecodeError:
            continue
    return ""


def _likely_text(content_type: Optional[str]) -> bool:
    if not content_type:
        return False
    return content_type.startswith(_TEXTUAL_MIME_PREFIXES)


def _likely_image(content_type: Optional[str]) -> bool:
    if not content_type:
        return False
    return content_type.startswith(_IMAGE_MIME_PREFIXES)


def _payload_to_text(payload: Optional[bytes], content_type: Optional[str]) -> str:
    if not payload:
        return ""

    if _likely_text(content_type):
        return _decode_text_payload(payload)

    if _likely_image(content_type):
        ocr_text = run_ocr(payload)
        if ocr_text:
            return ocr_text

    text = _decode_text_payload(payload)
    if text.strip():
        return text

    ocr_text = run_ocr(payload)
    if ocr_text:
        return ocr_text

    return ""


def _extend_address(text_blob: str, match: re.Match[str]) -> str:
    value = match.group("value").strip()
    following = text_blob[match.end() :].splitlines()
    for line in following:
        candidate = line.strip()
        if not candidate:
            continue
        lower = candidate.lower()
        if any(lower.startswith(prefix) for prefix in _NEXT_LINE_FIELD_PREFIXES):
            break
        value = f"{value} {candidate}".strip()
        break
    return value


def _extract_state_from_address(address: Optional[str]) -> Optional[str]:
    if not address:
        return None
    matches = _STATE_CODE_PATTERN.findall(address.upper())
    for match in matches:
        if match in _US_STATE_CODES:
            return match
    return None


def extract_structured_data(
    front_document: Optional[bytes], *, content_type: Optional[str] = None
) -> dict[str, Optional[object]]:
    """Parse coarse structured fields from the provided document bytes."""
    text_blob = _payload_to_text(front_document, content_type)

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
            value = match.group("value").strip()
            if field == "address":
                value = _extend_address(text_blob, match)
            extracted[field] = value

    extracted["dob"] = _parse_date(extracted["dob"])  # type: ignore[arg-type]
    extracted["expiration_date"] = _parse_date(extracted["expiration_date"])  # type: ignore[arg-type]

    if isinstance(extracted["address"], str):
        extracted["issuing_state"] = _extract_state_from_address(extracted["address"])

    return extracted
