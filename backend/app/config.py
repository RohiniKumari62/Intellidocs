from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    # Supabase: login and PostgreSQL
    supabase_url: str
    supabase_publishable_key: str
    database_url: str

    # Any OpenAI-compatible service: Groq, OpenAI, or Ollama (http://localhost:11434/v1)
    llm_base_url: str = "https://api.groq.com/openai/v1"
    llm_api_key: str = ""
    llm_model: str = "openai/gpt-oss-20b"

    data_dir: Path = ROOT / "data"
    allowed_origins: str = "http://localhost:5173"
    guest_login: bool = False  # also needs "Anonymous sign-ins" switched on in Supabase

    max_file_mb: int = 10
    max_documents: int = 50
    max_questions_per_day: int = 100
    guest_max_documents: int = 3
    guest_max_questions_per_day: int = 15

    @property
    def sqlalchemy_url(self) -> str:
        """Supabase gives postgresql://..., SQLAlchemy needs the driver named too."""
        for prefix in ("postgres://", "postgresql://"):
            if self.database_url.startswith(prefix):
                return "postgresql+psycopg://" + self.database_url.removeprefix(prefix)
        return self.database_url


settings = Settings()
UPLOAD_DIR = settings.data_dir / "uploads"
CHROMA_DIR = settings.data_dir / "chroma"
for folder in (UPLOAD_DIR, CHROMA_DIR):
    folder.mkdir(parents=True, exist_ok=True)
