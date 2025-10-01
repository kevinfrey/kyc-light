"""Utilities for parsing structured data out of uploaded ID scans."""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional
import re

from .ocr import run_ocr


_LINE_SPLIT_REGEX = re.compile(r"\r?\n")

_FIELD_PATTERNS: dict[str, tuple[re.Pattern[str], ...]] = {
    "name": (
        re.compile(r"^name\b[\s:|-]*(?P<value>.+)$", re.IGNORECASE | re.MULTILINE),
    ),
    "dob": (
        re.compile(r"^dob\b[\s:|-]*(?P<value>.+)$", re.IGNORECASE | re.MULTILINE),
    ),
    "address": (
        re.compile(r"^address\b[\s:|-]*(?P<value>.+)$", re.IGNORECASE | re.MULTILINE),
    ),
    "license_number": (
        re.compile(
            r"^(?:license|licence)\s+(?:number|no|#)[\s:|-]*(?P<value>[A-Z0-9-]+)$",
            re.IGNORECASE | re.MULTILINE,
        ),
        re.compile(r"^id\s*(?:number|#)[\s:|-]*(?P<value>[A-Z0-9-]+)$", re.IGNORECASE | re.MULTILINE),
        re.compile(r"^dl#\s*[\s:|-]*(?P<value>[A-Z0-9-]+)$", re.IGNORECASE | re.MULTILINE),
        re.compile(r"^no[\s:|-]*(?P<value>[A-Z0-9-]+)$", re.IGNORECASE | re.MULTILINE),
    ),
    "expiration_date": (
        re.compile(
            r"^(?:expiration\s+date|expires?|exp)\b[\s:|-]*(?P<value>.+)$",
            re.IGNORECASE | re.MULTILINE,
        ),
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

_CANADIAN_PROVINCE_CODES = {
    "AB",
    "BC",
    "MB",
    "NB",
    "NL",
    "NS",
    "NT",
    "NU",
    "ON",
    "PE",
    "QC",
    "SK",
    "YT",
}

_VALID_REGION_CODES = _US_STATE_CODES | _CANADIAN_PROVINCE_CODES

_TEXTUAL_MIME_PREFIXES = ("text/", "application/json", "application/xml")
_IMAGE_MIME_PREFIXES = ("image/",)
_NEXT_LINE_FIELD_PREFIXES = (
    "name",
    "dob",
    "license",
    "licence",
    "id#",
    "id ",
    "sex",
    "expires",
    "expiration",
    "exp",
    "issued",
    "restrictions",
    "endorsements",
)

_INLINE_DOB_PATTERN = re.compile(r"\bDOB\b[\s:|-]*(?P<value>[^\n\r]+)", re.IGNORECASE)
_INLINE_LICENSE_PATTERN = re.compile(
    r"(?:licen[cs]e\s*(?:number|no|#)|\bNo)\s*[:#-]?(?P<value>[A-Z0-9-]{4,})",
    re.IGNORECASE,
)


def _parse_date(value: Optional[str]) -> Optional[date]:
    if not value:
        return None

    cleaned = value.strip().strip("'\"")
    for fmt in (
        "%Y-%m-%d",
        "%m/%d/%Y",
        "%d-%b-%Y",
        "%m-%d-%Y",
        "%d %b %Y",
        "%d %B %Y",
    ):
        try:
            return datetime.strptime(cleaned, fmt).date()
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


def _extract_state_from_address(address: Optional[str]) -> Optional[str]:
    if not address:
        return None
    matches = re.findall(r"\b([A-Z]{2})\b", address.upper())
    for match in matches:
        if match in _VALID_REGION_CODES:
            return match
    return None


def _find_first_match(text_blob: str, patterns: tuple[re.Pattern[str], ...]) -> Optional[re.Match[str]]:
    for pattern in patterns:
        match = pattern.search(text_blob)
        if match:
            return match
    return None


def _fallback_name(lines: list[str]) -> tuple[Optional[str], Optional[int]]:
    for idx, raw_line in enumerate(lines):
        clean = raw_line.strip()
        if not clean:
            continue
        if "," not in clean:
            continue
        last, rest = [part.strip() for part in clean.split(",", 1)]
        if not last or not rest:
            continue
        if not last.isupper():
            continue
        formatted = f"{rest} {last}".strip()
        return formatted, idx
    return None, None


def _fallback_address(lines: list[str], name_index: Optional[int]) -> Optional[str]:
    if name_index is None:
        return None
    collected: list[str] = []
    for raw in lines[name_index + 1 :]:
        clean = raw.strip()
        if not clean:
            continue
        lower = clean.lower()
        if any(lower.startswith(prefix) for prefix in _NEXT_LINE_FIELD_PREFIXES):
            break
        collected.append(clean)
        if len(collected) >= 2:
            break
    if collected:
        return " ".join(collected)
    return None


def _extend_address_with_follow_up(text_blob: str, match: re.Match[str]) -> str:
    value = match.group("value").strip()
    for line in text_blob[match.end() :].splitlines():
        clean = line.strip()
        if not clean:
            continue
        lower = clean.lower()
        if any(lower.startswith(prefix) for prefix in _NEXT_LINE_FIELD_PREFIXES):
            break
        value = f"{value} {clean}".strip()
        break
    return value


def _sanitize_identifier(value: str) -> str:
    return re.sub(r"[^A-Z0-9-]", "", value.upper())


def extract_structured_data(
    front_document: Optional[bytes], *, content_type: Optional[str] = None
) -> dict[str, Optional[object]]:
    """Parse coarse structured fields from the provided document bytes."""
    text_blob = _payload_to_text(front_document, content_type)
    lines = [line for line in _LINE_SPLIT_REGEX.split(text_blob)]

    extracted: dict[str, Optional[object]] = {
        "name": None,
        "dob": None,
        "address": None,
        "license_number": None,
        "expiration_date": None,
        "issuing_state": None,
    }

    match = _find_first_match(text_blob, _FIELD_PATTERNS["name"])
    name_index: Optional[int] = None
    if match:
        extracted["name"] = match.group("value").strip()
    else:
        name_value, name_index = _fallback_name(lines)
        if name_value:
            extracted["name"] = name_value

    match = _find_first_match(text_blob, _FIELD_PATTERNS["dob"])
    if match:
        extracted["dob"] = match.group("value").strip()
    else:
        inline = _INLINE_DOB_PATTERN.search(text_blob)
        if inline:
            extracted["dob"] = inline.group("value").strip()

    match = _find_first_match(text_blob, _FIELD_PATTERNS["address"])
    if match:
        extracted["address"] = _extend_address_with_follow_up(text_blob, match)
    else:
        fallback_address = _fallback_address(lines, name_index)
        if fallback_address:
            extracted["address"] = fallback_address

    match = _find_first_match(text_blob, _FIELD_PATTERNS["license_number"])
    if match:
        extracted["license_number"] = _sanitize_identifier(match.group("value"))
    else:
        inline_id = _INLINE_LICENSE_PATTERN.search(text_blob)
        if inline_id:
            extracted["license_number"] = _sanitize_identifier(inline_id.group("value"))

    match = _find_first_match(text_blob, _FIELD_PATTERNS["expiration_date"])
    if match:
        extracted["expiration_date"] = match.group("value").strip()

    extracted["dob"] = _parse_date(extracted["dob"])  # type: ignore[arg-type]
    extracted["expiration_date"] = _parse_date(extracted["expiration_date"])  # type: ignore[arg-type]

    if isinstance(extracted["address"], str):
        extracted["issuing_state"] = _extract_state_from_address(extracted["address"])

    return extracted
