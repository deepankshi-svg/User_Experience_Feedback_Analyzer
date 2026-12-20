import json
import sqlite3
from datetime import datetime
from typing import Any, Dict, List, Optional

from config import Config

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS feedback_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    feedback_text TEXT NOT NULL,
    primary_emotion VARCHAR(50) NOT NULL,
    primary_probability REAL NOT NULL,
    detected_emotions TEXT NOT NULL,
    probabilities TEXT NOT NULL,
    features TEXT NOT NULL,
    feature_emotions TEXT NOT NULL,
    source VARCHAR(20) NOT NULL DEFAULT 'single',
    batch_id VARCHAR(64),
    filename VARCHAR(255),
    below_threshold_fallback INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
"""


def _connect_sqlite() -> sqlite3.Connection:
    Config.SQLITE_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(Config.SQLITE_DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def _connect_mysql():
    """
    Optional MySQL connector for future migration.
    Requires `pip install pymysql` and DB_BACKEND=mysql in environment variables.
    """
    import pymysql
    import pymysql.cursors

    return pymysql.connect(
        host=Config.MYSQL_HOST,
        port=Config.MYSQL_PORT,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
        database=Config.MYSQL_DATABASE,
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
    )


def _deserialize_row(row: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "feedback_text": row["feedback_text"],
        "primary_emotion": row["primary_emotion"],
        "primary_probability": float(row["primary_probability"]),
        "detected_emotions": json.loads(row["detected_emotions"]),
        "probabilities": json.loads(row["probabilities"]),
        "features": json.loads(row["features"]),
        "feature_emotions": json.loads(row["feature_emotions"]),
        "source": row["source"],
        "batch_id": row["batch_id"],
        "filename": row["filename"],
        "below_threshold_fallback": bool(row["below_threshold_fallback"]),
        "created_at": row["created_at"],
    }


class FeedbackDatabase:
    """Repository layer supporting SQLite initially and optional MySQL migration."""

    def __init__(self, backend: Optional[str] = None):
        self.backend = (backend or Config.DB_BACKEND).lower()
        if self.backend not in {"sqlite", "mysql"}:
            raise ValueError(f"Unsupported DB_BACKEND: {self.backend}")
        self.init_db()

    def _get_connection(self):
        if self.backend == "mysql":
            return _connect_mysql()
        return _connect_sqlite()

    def _placeholder(self) -> str:
        return "%s" if self.backend == "mysql" else "?"

    def init_db(self) -> None:
        sql = SCHEMA_SQL
        if self.backend == "mysql":
            sql = sql.replace(
                "INTEGER PRIMARY KEY AUTOINCREMENT", "INT PRIMARY KEY AUTO_INCREMENT"
            )
            sql = sql.replace("REAL NOT NULL", "DOUBLE NOT NULL")
            sql = sql.replace("VARCHAR(20)", "VARCHAR(20)")

        conn = self._get_connection()
        try:
            cur = conn.cursor()
            cur.execute(sql)
            if self.backend == "sqlite":
                conn.commit()
        finally:
            conn.close()

    def save_feedback(
        self,
        analysis: Dict[str, Any],
        source: str = "single",
        batch_id: Optional[str] = None,
        filename: Optional[str] = None,
    ) -> int:
        ph = self._placeholder()
        sql = f"""
            INSERT INTO feedback_history (
                feedback_text, primary_emotion, primary_probability,
                detected_emotions, probabilities, features, feature_emotions,
                source, batch_id, filename, below_threshold_fallback, created_at
            ) VALUES ({', '.join([ph] * 12)})
        """
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        params = (
            analysis["text"],
            analysis["primary_emotion"],
            float(analysis["primary_probability"]),
            json.dumps(analysis["detected_emotions"]),
            json.dumps(analysis["probabilities"]),
            json.dumps(analysis["features"]),
            json.dumps(analysis["feature_emotions"]),
            source,
            batch_id,
            filename,
            1 if analysis.get("below_threshold_fallback") else 0,
            created_at,
        )

        conn = self._get_connection()
        try:
            cur = conn.cursor()
            cur.execute(sql, params)
            record_id = cur.lastrowid
            if self.backend == "sqlite":
                conn.commit()
            return int(record_id)
        finally:
            conn.close()

    def save_feedback_batch(
        self,
        analyses: List[Dict[str, Any]],
        batch_id: str,
        filename: str,
    ) -> int:
        if not analyses:
            return 0
        ph = self._placeholder()
        sql = f"""
            INSERT INTO feedback_history (
                feedback_text, primary_emotion, primary_probability,
                detected_emotions, probabilities, features, feature_emotions,
                source, batch_id, filename, below_threshold_fallback, created_at
            ) VALUES ({', '.join([ph] * 12)})
        """
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        rows = [
            (
                a["text"],
                a["primary_emotion"],
                float(a["primary_probability"]),
                json.dumps(a["detected_emotions"]),
                json.dumps(a["probabilities"]),
                json.dumps(a["features"]),
                json.dumps(a["feature_emotions"]),
                "csv",
                batch_id,
                filename,
                1 if a.get("below_threshold_fallback") else 0,
                created_at,
            )
            for a in analyses
        ]

        conn = self._get_connection()
        try:
            cur = conn.cursor()
            cur.executemany(sql, rows)
            if self.backend == "sqlite":
                conn.commit()
            return len(rows)
        finally:
            conn.close()

    def get_all_records(self) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cur = conn.cursor()
            cur.execute("SELECT * FROM feedback_history ORDER BY id DESC")
            rows = cur.fetchall()
            return [_deserialize_row(dict(r)) for r in rows]
        finally:
            conn.close()

    def get_history(
        self,
        search: str = "",
        emotion: str = "",
        feature: str = "",
        source: str = "",
        date_from: str = "",
        date_to: str = "",
        limit: int = 500,
    ) -> List[Dict[str, Any]]:
        records = self.get_all_records()
        search_lower = search.strip().lower()
        emotion_filter = emotion.strip()
        feature_filter = feature.strip()
        source_filter = source.strip().lower()
        date_from_clean = date_from.strip()
        date_to_clean = date_to.strip()

        filtered: List[Dict[str, Any]] = []
        for r in records:
            if search_lower and search_lower not in r["feedback_text"].lower():
                continue
            if emotion_filter and emotion_filter not in r["detected_emotions"] and r["primary_emotion"] != emotion_filter:
                continue
            if feature_filter and feature_filter not in r["features"]:
                continue
            if source_filter and r["source"].lower() != source_filter:
                continue
            rec_date = (r.get("created_at") or "")[:10]
            if date_from_clean and (not rec_date or rec_date < date_from_clean):
                continue
            if date_to_clean and (not rec_date or rec_date > date_to_clean):
                continue
            filtered.append(r)
            if len(filtered) >= limit:
                break
        return filtered

    def get_feedback_by_id(self, record_id: int) -> Optional[Dict[str, Any]]:
        ph = self._placeholder()
        conn = self._get_connection()
        try:
            cur = conn.cursor()
            cur.execute(f"SELECT * FROM feedback_history WHERE id = {ph}", (record_id,))
            row = cur.fetchone()
            return _deserialize_row(dict(row)) if row else None
        finally:
            conn.close()

    def delete_feedback(self, record_id: int) -> bool:
        ph = self._placeholder()
        conn = self._get_connection()
        try:
            cur = conn.cursor()
            cur.execute(f"DELETE FROM feedback_history WHERE id = {ph}", (record_id,))
            deleted = cur.rowcount > 0
            if self.backend == "sqlite":
                conn.commit()
            return deleted
        finally:
            conn.close()

    def clear_history(self) -> int:
        conn = self._get_connection()
        try:
            cur = conn.cursor()
            cur.execute("DELETE FROM feedback_history")
            deleted = cur.rowcount
            if self.backend == "sqlite":
                conn.commit()
            return int(deleted)
        finally:
            conn.close()
