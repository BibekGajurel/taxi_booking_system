"""Project-wide paths and environment configuration."""

from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT / ".env"
SCHEMA_PATH = PROJECT_ROOT / "app" / "database" / "schema.sql"
SQLITE_DATABASE = PROJECT_ROOT / "data" / "nepal_ride.db"
LOGIN_BACKGROUND = PROJECT_ROOT / "assets" / "images" / "login_background.png"

load_dotenv(ENV_FILE)
