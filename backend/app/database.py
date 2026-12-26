from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings

is_postgres = settings.sqlalchemy_url.startswith("postgresql")
engine = create_engine(
    settings.sqlalchemy_url,
    pool_pre_ping=True,
    # Supabase's connection pooler can't reuse prepared statements.
    connect_args={"prepare_threshold": None} if is_postgres else {"check_same_thread": False, "timeout": 15},
)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    with SessionLocal() as db:
        yield db


def prepare_database() -> None:
    """Create missing tables and columns. Runs at every start, so a new setup needs no manual step."""
    from app import models  # noqa: F401  (registers the tables)

    Base.metadata.create_all(engine)
    if not is_postgres:
        return
    with engine.begin() as connection:
        # Upgrade a "documents" table made by the first version of IntelliDocs.
        for column in (
            "status VARCHAR(20) NOT NULL DEFAULT 'ready'",
            "error VARCHAR(300)",
            "page_count INTEGER NOT NULL DEFAULT 0",
            "chunk_count INTEGER NOT NULL DEFAULT 0",
        ):
            connection.execute(text(f"ALTER TABLE documents ADD COLUMN IF NOT EXISTS {column}"))
        # Supabase publishes these tables through its own API. Row Level Security with no
        # policy blocks that route, leaving this backend as the only way in.
        for table in Base.metadata.tables:
            connection.execute(text(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY"))
