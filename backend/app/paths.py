from pathlib import Path
import os


BASE_DIR = Path(
    os.getenv(
        "INTELLIDOCS_DATA_ROOT",
        Path(__file__).resolve().parents[2]
    )
)

UPLOAD_DIR = BASE_DIR / "data" / "uploads"

CHROMA_DIR = BASE_DIR / "chroma_db"

UPLOAD_DIR.mkdir(
    parents=True,
    exist_ok=True
)

CHROMA_DIR.mkdir(
    parents=True,
    exist_ok=True
)