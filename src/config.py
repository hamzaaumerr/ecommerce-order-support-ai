from pathlib import Path
import gzip
import os
import shutil

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
DEFAULT_DB_PATH = PROCESSED_DATA_DIR / "ecommerce_support.db"
DEFAULT_DB_ARCHIVE = PROCESSED_DATA_DIR / "ecommerce_support.db.gz"


def get_setting(name: str, default: str | None = None) -> str | None:
    """Read a setting from Streamlit secrets first, then environment variables."""
    try:
        value = st.secrets.get(name)
        if value:
            return str(value)
    except Exception:
        pass
    return os.getenv(name, default)


def get_database_path() -> Path:
    """Return the SQLite path and unpack the bundled demo DB on first cloud run."""
    configured = get_setting("DATABASE_PATH")
    if configured:
        return Path(configured)

    if not DEFAULT_DB_PATH.exists() and DEFAULT_DB_ARCHIVE.exists():
        DEFAULT_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(DEFAULT_DB_ARCHIVE, "rb") as source:
            with DEFAULT_DB_PATH.open("wb") as destination:
                shutil.copyfileobj(source, destination)

    return DEFAULT_DB_PATH
