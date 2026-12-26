"""Turn an uploaded file into pages of plain text."""
from pathlib import Path

from docx import Document as open_docx
from docx.table import Table
from pypdf import PdfReader

MAX_PAGES = 500


class UnreadableFile(ValueError):
    """The message is shown to the person who uploaded the file."""


def clean(text: str) -> str:
    lines = (" ".join(line.split()) for line in text.replace("\x00", "").splitlines())
    return "\n".join(line for line in lines if line)


def _pdf(path: Path) -> list[dict]:
    try:
        reader = PdfReader(str(path))
        if reader.is_encrypted and not reader.decrypt(""):
            raise UnreadableFile("This PDF is password protected. Remove the password, then upload it again.")
        if len(reader.pages) > MAX_PAGES:
            raise UnreadableFile(f"This PDF has more than {MAX_PAGES} pages. Split it into smaller files.")
        return [{"page": n, "text": clean(page.extract_text() or "")} for n, page in enumerate(reader.pages, 1)]
    except UnreadableFile:
        raise
    except Exception as error:
        raise UnreadableFile("This PDF is damaged and can't be opened.") from error


def _table_text(table: Table) -> str:
    rows = []
    for row in table.rows:
        cells = []
        for cell in row.cells:
            text = " ".join(cell.text.split())
            if text and (not cells or cells[-1] != text):  # merged cells repeat their text
                cells.append(text)
        rows.append(" | ".join(cells))
    return "\n".join(rows)


def _docx(path: Path) -> list[dict]:
    try:
        document = open_docx(str(path))
        parts = [_table_text(b) if isinstance(b, Table) else b.text for b in document.iter_inner_content()]
    except Exception as error:
        raise UnreadableFile("This Word file is damaged and can't be opened.") from error
    return [{"page": None, "text": clean("\n".join(parts))}]


def _txt(path: Path) -> list[dict]:
    raw = path.read_bytes()
    encodings = ["utf-16"] if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else ["utf-8-sig", "cp1252"]
    for encoding in encodings:
        try:
            return [{"page": None, "text": clean(raw.decode(encoding))}]
        except UnicodeDecodeError:
            continue
    return [{"page": None, "text": clean(raw.decode("utf-8", errors="ignore"))}]


READERS = {".pdf": _pdf, ".docx": _docx, ".txt": _txt}


def extract_text(path: Path) -> list[dict]:
    pages = [p for p in READERS[path.suffix.lower()](path) if p["text"]]
    if not pages:
        raise UnreadableFile("No text found. If this is a scan or a photo, convert it to searchable text first.")
    return pages
