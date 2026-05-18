"""
PDF text extraction with fallback to OCR.
Primary: pdfplumber for table-heavy bank statements
Fallback: pytesseract + pdf2image for scanned PDFs
"""

from pathlib import Path
from typing import Tuple
import pdfplumber
from pdf2image import convert_from_path
import pytesseract
from loguru import logger


def extract_text_pdfplumber(filepath: str) -> Tuple[str, bool]:
    """
    Extract text from PDF using pdfplumber.
    Returns: (text, has_text_layer)
    """
    try:
        text_content = []
        has_text = False

        with pdfplumber.open(filepath) as pdf:
            for page_num, page in enumerate(pdf.pages, start=1):
                page_text = page.extract_text()
                if page_text and page_text.strip():
                    has_text = True
                    text_content.append(f"--- Page {page_num} ---\n{page_text}")

        full_text = "\n\n".join(text_content)
        return full_text, has_text

    except Exception as e:
        logger.error(f"pdfplumber extraction failed for {filepath}: {e}")
        return "", False


def extract_text_ocr(filepath: str) -> str:
    """
    Extract text from PDF using OCR (pytesseract + pdf2image fallback).
    For scanned or image-based PDFs.
    """
    try:
        logger.info(f"Falling back to OCR for {filepath}")
        images = convert_from_path(filepath)
        text_content = []

        for page_num, image in enumerate(images, start=1):
            page_text = pytesseract.image_to_string(image)
            if page_text.strip():
                text_content.append(f"--- Page {page_num} (OCR) ---\n{page_text}")

        full_text = "\n\n".join(text_content)
        return full_text

    except Exception as e:
        logger.error(f"OCR extraction failed for {filepath}: {e}")
        return ""


def extract_text(filepath: str, ocr_threshold: float = 0.1) -> str:
    """
    Extract text from PDF with intelligent fallback to OCR.
    
    Args:
        filepath: path to PDF file
        ocr_threshold: if extracted text is less than this fraction of expected size,
                      trigger OCR fallback
    
    Returns:
        extracted text content
    """
    if not Path(filepath).exists():
        logger.error(f"PDF file not found: {filepath}")
        return ""

    logger.info(f"Extracting text from: {filepath}")

    # Try pdfplumber first
    text, has_text_layer = extract_text_pdfplumber(filepath)

    # If limited text detected, try OCR fallback
    if not has_text_layer or len(text) < 100:  # arbitrary threshold
        logger.info(f"Limited text extracted ({len(text)} chars), trying OCR fallback")
        ocr_text = extract_text_ocr(filepath)
        if len(ocr_text) > len(text):  # OCR yielded more content
            text = ocr_text
    logger.info(f"Successfully extracted {len(text)} characters from {filepath}")
    return text


def list_pdf_files(directory: str) -> list[str]:
    """List all PDF files in a directory recursively."""
    dir_path = Path(directory)
    if not dir_path.exists():
        logger.warning(f"Directory does not exist: {directory}")
        return []

    pdf_files = sorted(dir_path.rglob("*.pdf"))
    logger.info(f"Found {len(pdf_files)} PDF files in {directory} (recursive)")
    return [str(f) for f in pdf_files]
