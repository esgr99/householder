"""Turn a receipt image into text.

The extractor is a FastAPI dependency (see get_text_extractor) so it can be swapped,
for example for a vision LLM, and replaced with a fake in tests.
"""

from typing import Annotated, Protocol

import pytesseract
from fastapi import Depends
from PIL import Image, ImageOps

from app.config import SettingsDep

# Tesseract reads small text badly; upscale narrow images to roughly this width.
MIN_OCR_WIDTH = 1200


class OcrError(Exception):
    pass


class TextExtractor(Protocol):
    def __call__(self, image: Image.Image) -> str: ...


def preprocess(image: Image.Image) -> Image.Image:
    gray = ImageOps.grayscale(image)
    if gray.width < MIN_OCR_WIDTH:
        scale = MIN_OCR_WIDTH / gray.width
        gray = gray.resize((MIN_OCR_WIDTH, round(gray.height * scale)), Image.Resampling.LANCZOS)
    return ImageOps.autocontrast(gray, cutoff=1)


class TesseractExtractor:
    def __init__(self, language: str) -> None:
        self.language = language

    def __call__(self, image: Image.Image) -> str:
        try:
            # --psm 4: a single column of text of variable sizes, which is what receipts are.
            return pytesseract.image_to_string(
                preprocess(image), lang=self.language, config="--psm 4"
            )
        except (pytesseract.TesseractError, pytesseract.TesseractNotFoundError) as exc:
            raise OcrError(str(exc)) from exc


def get_text_extractor(settings: SettingsDep) -> TextExtractor:
    return TesseractExtractor(settings.ocr_language)


TextExtractorDep = Annotated[TextExtractor, Depends(get_text_extractor)]
