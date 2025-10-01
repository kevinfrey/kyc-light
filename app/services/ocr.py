"""Thin OCR abstraction that delegates to Tesseract via pytesseract."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from io import BytesIO
from typing import Optional

import pytesseract
from PIL import Image, UnidentifiedImageError


class OcrUnavailableError(RuntimeError):
    """Raised when the OCR backend is not available on the host."""


def _ensure_tesseract_available() -> None:
    try:
        pytesseract.get_tesseract_version()
    except (FileNotFoundError, pytesseract.pytesseract.TesseractNotFoundError) as exc:  # type: ignore[attr-defined]
        raise OcrUnavailableError(
            "Tesseract binary not found. Install it and ensure it is on PATH."
        ) from exc


@dataclass(frozen=True)
class OcrResult:
    text: str


class OcrEngine:
    """Production-grade OCR wrapper using Tesseract."""

    def __init__(self) -> None:
        _ensure_tesseract_available()

    @lru_cache(maxsize=32)
    def _build_config(self, psm: int = 6, oem: int = 3) -> str:
        return f"--oem {oem} --psm {psm}"

    def extract_text(self, payload: bytes, *, lang: str = "eng") -> OcrResult:
        try:
            image = Image.open(BytesIO(payload))
        except UnidentifiedImageError as exc:
            raise ValueError("Unsupported image payload for OCR") from exc

        config = self._build_config()
        text = pytesseract.image_to_string(image, lang=lang, config=config)
        return OcrResult(text=text)


def run_ocr(payload: Optional[bytes]) -> Optional[str]:
    if not payload:
        return None

    try:
        engine = OcrEngine()
    except OcrUnavailableError:
        return None

    try:
        result = engine.extract_text(payload)
    except ValueError:
        return None

    return result.text
