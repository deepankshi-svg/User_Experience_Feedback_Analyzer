import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    """Application configuration with SQLite default and optional MySQL switch."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-ux-feedback-analyzer-change-in-production")

    # Model artifact paths (existing trained scikit-learn artifacts - read-only)
    MODEL_PATH = BASE_DIR / "final_emotion_model.pkl"
    VECTORIZER_PATH = BASE_DIR / "final_tfidf_vectorizer.pkl"
    THRESHOLDS_PATH = BASE_DIR / "emotion_thresholds.pkl"
    DATASET_PATH = BASE_DIR / "data" / "final_dataset.csv"

    # Safe file upload & export settings
    UPLOAD_FOLDER = BASE_DIR / "uploads"
    EXPORT_FOLDER = BASE_DIR / "exports"
    ALLOWED_EXTENSIONS = {"csv"}
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB limit
    MAX_CSV_ROWS = 5000

    # Database settings
    # Default: SQLite (zero setup for local college project)
    # To migrate to MySQL later, set DB_BACKEND=mysql and provide MYSQL_* env vars.
    DB_BACKEND = os.environ.get("DB_BACKEND", "sqlite").lower()
    SQLITE_DB_PATH = BASE_DIR / "database" / "feedback_analyzer.db"

    MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
    MYSQL_PORT = int(os.environ.get("MYSQL_PORT", "3306"))
    MYSQL_USER = os.environ.get("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "")
    MYSQL_DATABASE = os.environ.get("MYSQL_DATABASE", "ux_feedback_analyzer")

    # Exact emotion labels supported by the existing dataset and trained model
    EMOTION_LABELS = [
        "Joy",
        "Trust",
        "Fear",
        "Surprise",
        "Sadness",
        "Disgust",
        "Anger",
        "Anticipation",
        "Neutral",
    ]
