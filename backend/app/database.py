import os
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker, declarative_base

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATABASE_URL = os.environ.get("DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'tiffintrack.db')}")

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})


@event.listens_for(engine, "connect")
def _enable_foreign_keys(dbapi_conn, _):
    cur = dbapi_conn.cursor()
    cur.execute("PRAGMA foreign_keys=ON")
    cur.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


def ensure_schema_upgrades():
    """Add new columns to existing SQLite tables without losing data."""
    with engine.begin() as conn:
        cols = {row[1] for row in conn.execute(text("PRAGMA table_info(tiffin_records)"))}
        if cols:
            if "extra_amount_paise" not in cols:
                conn.execute(text("ALTER TABLE tiffin_records ADD COLUMN extra_amount_paise INTEGER NOT NULL DEFAULT 0"))
            if "extra_note" not in cols:
                conn.execute(text("ALTER TABLE tiffin_records ADD COLUMN extra_note TEXT"))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
