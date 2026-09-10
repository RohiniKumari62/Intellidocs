from pathlib import Path

from docx import Document
from pypdf import PdfReader


def clean_text(text: str) -> str:
    """
    Clean extracted text by removing
    unnecessary blank lines and spaces.
    """

    lines = []

    for line in text.splitlines():
        line = line.strip()

        if line:
            lines.append(line)

    return "\n".join(lines)


def extract_from_pdf(file_path: Path) -> list[dict]:
    """
    Extract text from each PDF page.
    """

    reader = PdfReader(str(file_path))

    pages = []

    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""

        text = clean_text(text)

        if text:
            pages.append(
                {
                    "page_number": page_number,
                    "text": text
                }
            )

    return pages


def extract_from_docx(file_path: Path) -> list[dict]:
    """
    Extract text from a DOCX document.
    """

    document = Document(str(file_path))

    paragraphs = []

    for paragraph in document.paragraphs:
        text = paragraph.text.strip()

        if text:
            paragraphs.append(text)

    text = clean_text("\n".join(paragraphs))

    if not text:
        return []

    return [
        {
            "page_number": None,
            "text": text
        }
    ]


def extract_from_txt(file_path: Path) -> list[dict]:
    """
    Extract text from a TXT document.
    """

    text = file_path.read_text(
        encoding="utf-8",
        errors="ignore"
    )

    text = clean_text(text)

    if not text:
        return []

    return [
        {
            "page_number": None,
            "text": text
        }
    ]


def extract_text(file_path: Path) -> list[dict]:
    """
    Detect file type and extract its text.
    """

    extension = file_path.suffix.lower()

    if extension == ".pdf":
        return extract_from_pdf(file_path)

    if extension == ".docx":
        return extract_from_docx(file_path)

    if extension == ".txt":
        return extract_from_txt(file_path)

    raise ValueError(
        f"Unsupported file type: {extension}"
    )