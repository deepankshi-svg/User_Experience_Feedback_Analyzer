import csv
import io
import re
import uuid
from pathlib import Path
from typing import List, Optional

import pandas as pd
from flask import (
    Flask,
    Response,
    jsonify,
    render_template,
    request,
    send_from_directory,
)
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.utils import secure_filename

from analyzer.chatbot import UXAssistantChatbot
from analyzer.database import FeedbackDatabase
from analyzer.feature_extractor import get_supported_features, link_features_with_emotions
from analyzer.insights import (
    CORE_TREND_EMOTIONS,
    build_dashboard_analytics,
    build_emotion_trends,
    build_feedback_interpretation,
)
from analyzer.model_service import EmotionModelService
from config import Config

# Create required runtime directories safely
Config.UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
Config.EXPORT_FOLDER.mkdir(parents=True, exist_ok=True)
Config.SQLITE_DB_PATH.parent.mkdir(parents=True, exist_ok=True)

app = Flask(__name__)
app.config.from_object(Config)

# Initialize core services once on startup (reuses existing trained .pkl model)
model_service = EmotionModelService()
db = FeedbackDatabase()

# Preferred column names when auto-detecting feedback text in uploaded CSVs
PREFERRED_TEXT_COLUMNS = [
    "feedback",
    "comment",
    "comments",
    "review",
    "reviews",
    "sentence",
    "text",
    "message",
    "description",
    "body",
    "user_feedback",
    "content",
]

SAFE_FILE_ID_RE = re.compile(r"^[0-9a-f]{32}$")

# Real evaluation metrics measured directly from running final_emotion_model.pkl
# on the exact 70/15/15 split in final_evaluation.py (random_state=42).
VERIFIED_TEST_METRICS = {
    "split": {"train": 760, "validation": 163, "test": 163},
    "micro_f1": 0.510,
    "macro_f1": 0.356,
    "weighted_f1": 0.530,
    "per_emotion": [
        {"emotion": "Joy", "precision": 0.76, "recall": 0.62, "f1": 0.68, "support": 60},
        {"emotion": "Trust", "precision": 0.34, "recall": 0.86, "f1": 0.49, "support": 21},
        {"emotion": "Fear", "precision": 0.00, "recall": 0.00, "f1": 0.00, "support": 3},
        {"emotion": "Surprise", "precision": 0.40, "recall": 0.14, "f1": 0.21, "support": 14},
        {"emotion": "Sadness", "precision": 0.57, "recall": 0.78, "f1": 0.66, "support": 45},
        {"emotion": "Disgust", "precision": 0.25, "recall": 0.25, "f1": 0.25, "support": 8},
        {"emotion": "Anger", "precision": 0.07, "recall": 0.75, "f1": 0.12, "support": 4},
        {"emotion": "Anticipation", "precision": 0.47, "recall": 0.70, "f1": 0.56, "support": 23},
        {"emotion": "Neutral", "precision": 0.50, "recall": 0.15, "f1": 0.24, "support": 13},
    ],
}

# Initialize data-grounded UX Assistant chatbot (local analytics engine, future API ready)
chatbot = UXAssistantChatbot(db=db, model_service=model_service, verified_metrics=VERIFIED_TEST_METRICS)


def allowed_file(filename: str) -> bool:
    return (
        bool(filename)
        and "." in filename
        and filename.rsplit(".", 1)[1].lower() in Config.ALLOWED_EXTENSIONS
    )


def sanitize_csv_cell(value: object) -> object:
    """Prevent CSV/Excel formula injection on exported text values."""
    if isinstance(value, str) and value and value[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


def read_csv_safely(file_path: Path) -> pd.DataFrame:
    """Read an uploaded CSV trying common encodings and detecting delimiter issues."""
    last_error: Optional[Exception] = None
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            df = pd.read_csv(file_path, encoding=encoding)
            if len(df.columns) == 1 and ";" in str(df.columns[0]):
                df = pd.read_csv(file_path, encoding=encoding, sep=";")
            return df
        except UnicodeDecodeError as exc:
            last_error = exc
        except pd.errors.EmptyDataError as exc:
            raise ValueError("The uploaded CSV file is empty.") from exc
        except Exception as exc:
            raise ValueError(f"Could not parse CSV file: {exc}") from exc
    raise ValueError(f"Unable to decode CSV file encoding: {last_error}")


def detect_feedback_column(df: pd.DataFrame, requested: Optional[str] = None) -> str:
    """Pick the user-requested text column or auto-detect the best feedback column."""
    columns = [str(c) for c in df.columns]
    if not columns:
        raise ValueError("CSV file contains no columns.")

    if requested and requested in columns:
        return requested

    lower_map = {col.strip().lower(): col for col in columns}
    for candidate in PREFERRED_TEXT_COLUMNS:
        if candidate in lower_map:
            return lower_map[candidate]

    # Fallback: first text/object column with highest average character length
    best_col = None
    best_len = -1.0
    for col in columns:
        if pd.api.types.is_string_dtype(df[col]) or df[col].dtype == object:
            series = df[col].dropna().astype(str).str.strip()
            avg_len = float(series.str.len().mean()) if len(series) else 0.0
            if avg_len > best_len:
                best_len = avg_len
                best_col = col

    if best_col is not None:
        return best_col

    raise ValueError(
        "No text column found in CSV. Please include a column named 'feedback', 'comment', 'review', or 'sentence'."
    )


def enrich_prediction(prediction: dict) -> dict:
    """Combine ML emotion prediction with UX feature identification and linking."""
    linked = link_features_with_emotions(
        prediction["text"],
        prediction,
        predict_batch_fn=model_service.predict_batch,
    )
    return {
        **prediction,
        "features": linked["features"],
        "feature_emotions": linked["feature_emotions"],
    }


def _save_upload_temp(file_storage) -> tuple[str, Path]:
    """Safely validate and save uploaded CSV under a random UUID filename."""
    original_name = secure_filename(file_storage.filename or "")
    if not original_name:
        raise ValueError("Invalid filename. Please upload a valid .csv file.")
    if not allowed_file(original_name):
        raise ValueError("Unsupported file type. Only .csv files are allowed.")

    temp_name = f"{uuid.uuid4().hex}.csv"
    temp_path = (Config.UPLOAD_FOLDER / temp_name).resolve()
    if Config.UPLOAD_FOLDER.resolve() not in temp_path.parents:
        raise ValueError("Invalid upload path.")

    file_storage.save(str(temp_path))
    return original_name, temp_path


# ---------------------------------------------------------------------------
# Error handlers
# ---------------------------------------------------------------------------


@app.errorhandler(RequestEntityTooLarge)
def handle_file_too_large(_err):
    return (
        jsonify({"error": "File is too large. Maximum allowed CSV size is 5 MB."}),
        413,
    )


@app.errorhandler(404)
def handle_not_found(_err):
    if request.path.startswith("/api/"):
        return jsonify({"error": "API endpoint not found."}), 404
    return (
        render_template(
            "dashboard.html",
            active_page="dashboard",
            emotions=Config.EMOTION_LABELS,
            core_emotions=CORE_TREND_EMOTIONS,
        ),
        404,
    )


@app.errorhandler(500)
def handle_server_error(_err):
    if request.path.startswith("/api/"):
        return jsonify({"error": "An unexpected server error occurred."}), 500
    return "Internal server error", 500


# ---------------------------------------------------------------------------
# Page routes
# ---------------------------------------------------------------------------


@app.route("/")
@app.route("/dashboard")
def dashboard_page():
    return render_template(
        "dashboard.html",
        active_page="dashboard",
        emotions=Config.EMOTION_LABELS,
        core_emotions=CORE_TREND_EMOTIONS,
    )


@app.route("/home")
def home_page():
    stats = build_dashboard_analytics(db.get_all_records())
    model_info = model_service.get_model_info()
    return render_template(
        "home.html",
        active_page="dashboard",
        stats=stats,
        model_info=model_info,
        metrics=VERIFIED_TEST_METRICS,
        supported_features=get_supported_features(),
    )


@app.route("/analyze")
def analyze_page():
    return render_template(
        "analyze.html",
        active_page="analyze",
        emotions=Config.EMOTION_LABELS,
        thresholds=model_service.thresholds,
        supported_features=get_supported_features(),
    )


@app.route("/upload")
def upload_page():
    return render_template(
        "upload.html",
        active_page="upload",
        max_rows=Config.MAX_CSV_ROWS,
        max_size_mb=int(Config.MAX_CONTENT_LENGTH / (1024 * 1024)),
    )


@app.route("/analytics")
def analytics_page():
    return render_template(
        "analytics.html",
        active_page="analytics",
        emotions=Config.EMOTION_LABELS,
        core_emotions=CORE_TREND_EMOTIONS,
        model_info=model_service.get_model_info(),
        metrics=VERIFIED_TEST_METRICS,
    )


@app.route("/history")
def history_page():
    return render_template(
        "history.html",
        active_page="history",
        emotions=Config.EMOTION_LABELS,
        features=get_supported_features() + ["General Experience"],
    )


@app.route("/assistant")
def assistant_page():
    return render_template(
        "assistant.html",
        active_page="assistant",
        assistant_status=chatbot.get_status(),
    )


@app.route("/settings")
def settings_page():
    records = db.get_all_records()
    return render_template(
        "settings.html",
        active_page="settings",
        model_info=model_service.get_model_info(),
        metrics=VERIFIED_TEST_METRICS,
        assistant_status=chatbot.get_status(),
        db_backend=db.backend,
        total_records=len(records),
        supported_features=get_supported_features(),
    )


# ---------------------------------------------------------------------------
# API routes
# ---------------------------------------------------------------------------


@app.route("/api/model-info", methods=["GET"])
def api_model_info():
    return jsonify(
        {
            "model_info": model_service.get_model_info(),
            "verified_test_metrics": VERIFIED_TEST_METRICS,
            "supported_features": get_supported_features(),
            "db_backend": db.backend,
        }
    )


@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    payload = request.get_json(silent=True) or {}
    text = str(payload.get("feedback", "")).strip()

    if not text:
        return jsonify({"error": "Please enter feedback text before clicking Analyze."}), 400
    if len(text) < 3:
        return jsonify({"error": "Feedback text is too short. Please enter at least 3 characters."}), 400
    if len(text) > 5000:
        return jsonify({"error": "Feedback text is too long (maximum 5,000 characters)."}), 400

    try:
        raw_prediction = model_service.predict_one(text)
        result = enrich_prediction(raw_prediction)
        result["interpretation"] = build_feedback_interpretation(result)
        record_id = db.save_feedback(result, source="single")
        result["id"] = record_id
        result["thresholds"] = model_service.thresholds
        return jsonify(result), 200
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception:
        return jsonify({"error": "Failed to analyze feedback due to an internal error."}), 500


@app.route("/api/upload/preview", methods=["POST"])
def api_upload_preview():
    """Inspect uploaded CSV columns before full batch analysis."""
    if "file" not in request.files:
        return jsonify({"error": "No file part found in the request."}), 400
    file_storage = request.files["file"]
    if not file_storage or not file_storage.filename:
        return jsonify({"error": "Please select a CSV file."}), 400

    temp_path: Optional[Path] = None
    try:
        original_name, temp_path = _save_upload_temp(file_storage)
        df = read_csv_safely(temp_path)
        columns = [str(c) for c in df.columns]
        suggested = detect_feedback_column(df)
        sample_rows = df.head(3).fillna("").astype(str).to_dict(orient="records")
        return jsonify(
            {
                "filename": original_name,
                "row_count": int(len(df)),
                "columns": columns,
                "suggested_column": suggested,
                "sample_rows": sample_rows,
            }
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink(missing_ok=True)


@app.route("/api/upload", methods=["POST"])
def api_upload():
    """Validate CSV, analyze every feedback row in batch, save to DB, and create downloadable CSV."""
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded. Please choose a CSV file."}), 400
    file_storage = request.files["file"]
    if not file_storage or not file_storage.filename:
        return jsonify({"error": "Please select a valid CSV file before uploading."}), 400

    requested_col = request.form.get("text_column", "").strip() or None
    temp_path: Optional[Path] = None

    try:
        original_name, temp_path = _save_upload_temp(file_storage)
        df = read_csv_safely(temp_path)

        if len(df) == 0:
            return jsonify({"error": "The uploaded CSV contains headers but no data rows."}), 400

        text_col = detect_feedback_column(df, requested_col)

        # Clean empty rows safely
        raw_series = df[text_col].fillna("").astype(str).str.strip()
        valid_mask = raw_series.str.len() >= 2
        valid_df = df[valid_mask].copy().reset_index(drop=True)
        texts: List[str] = raw_series[valid_mask].tolist()
        skipped_empty = int(len(df) - len(valid_df))

        if not texts:
            return (
                jsonify(
                    {
                        "error": f"No valid feedback text found in column '{text_col}'. Please check your CSV."
                    }
                ),
                400,
            )

        if len(texts) > Config.MAX_CSV_ROWS:
            return (
                jsonify(
                    {
                        "error": f"CSV has {len(texts)} rows, exceeding the maximum allowed {Config.MAX_CSV_ROWS} rows per upload."
                    }
                ),
                400,
            )

        # Batch ML prediction + UX feature identification
        batch_preds = model_service.predict_batch(texts)
        enriched_results = [enrich_prediction(pred) for pred in batch_preds]

        # Store analyzed records in SQLite history
        batch_id = uuid.uuid4().hex
        db.save_feedback_batch(enriched_results, batch_id=batch_id, filename=original_name)

        # Build downloadable analyzed CSV safely
        export_rows = []
        for idx, res in enumerate(enriched_results):
            feature_links = "; ".join(
                f"{fe['feature']} ({fe['emotion']})" for fe in res["feature_emotions"]
            )
            row_dict = {
                "Row": idx + 1,
                "Feedback": sanitize_csv_cell(res["text"]),
                "Primary Emotion": res["primary_emotion"],
                "Primary Probability (%)": res["primary_probability"],
                "Detected Emotions": ", ".join(res["detected_emotions"]),
                "Detected Features": ", ".join(res["features"]),
                "Feature-Emotion Mapping": feature_links,
            }
            for emotion in Config.EMOTION_LABELS:
                row_dict[f"{emotion} (%)"] = res["probabilities"].get(emotion, 0.0)
            export_rows.append(row_dict)

        export_df = pd.DataFrame(export_rows)
        file_id = uuid.uuid4().hex
        export_path = Config.EXPORT_FOLDER / f"{file_id}.csv"
        export_df.to_csv(export_path, index=False, encoding="utf-8-sig")

        # Build concise batch summary
        batch_records = [
            {
                "feedback_text": r["text"],
                "primary_emotion": r["primary_emotion"],
                "primary_probability": r["primary_probability"],
                "detected_emotions": r["detected_emotions"],
                "features": r["features"],
                "feature_emotions": r["feature_emotions"],
                "source": "csv",
            }
            for r in enriched_results
        ]
        summary = build_dashboard_analytics(batch_records)

        table_rows = [
            {
                "row": idx + 1,
                "feedback_text": r["text"],
                "primary_emotion": r["primary_emotion"],
                "primary_probability": r["primary_probability"],
                "detected_emotions": r["detected_emotions"],
                "probabilities": r["probabilities"],
                "features": r["features"],
                "feature_emotions": r["feature_emotions"],
            }
            for idx, r in enumerate(enriched_results)
        ]

        return jsonify(
            {
                "batch_id": batch_id,
                "filename": original_name,
                "text_column": text_col,
                "total_analyzed": len(enriched_results),
                "skipped_empty": skipped_empty,
                "download_url": f"/api/download/{file_id}",
                "summary": {
                    "top_emotion": summary["top_emotion"],
                    "top_feature": summary["top_feature"],
                    "positive_count": summary["positive_count"],
                    "negative_count": summary["negative_count"],
                    "neutral_count": summary["neutral_count"],
                    "emotion_counts": summary["emotion_counts"],
                    "emotion_percentages": summary["emotion_percentages"],
                },
                "results": table_rows,
            }
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception:
        return jsonify({"error": "Failed to process CSV file due to an internal error."}), 500
    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink(missing_ok=True)


@app.route("/api/download/<file_id>", methods=["GET"])
def api_download(file_id: str):
    """Safely serve generated analyzed CSV export by strict UUID filename."""
    if not SAFE_FILE_ID_RE.match(file_id):
        return jsonify({"error": "Invalid download ID."}), 400

    filename = f"{file_id}.csv"
    target = (Config.EXPORT_FOLDER / filename).resolve()
    if Config.EXPORT_FOLDER.resolve() not in target.parents or not target.exists():
        return jsonify({"error": "Requested file was not found or has expired."}), 404

    return send_from_directory(
        str(Config.EXPORT_FOLDER.resolve()),
        filename,
        as_attachment=True,
        download_name="analyzed_feedback_results.csv",
        mimetype="text/csv",
    )


@app.route("/api/dashboard", methods=["GET"])
def api_dashboard():
    start_date = request.args.get("start_date", "")
    end_date = request.args.get("end_date", "")
    records = db.get_all_records()
    analytics = build_dashboard_analytics(records, start_date=start_date, end_date=end_date)
    return jsonify(analytics)


@app.route("/api/trends", methods=["GET"])
def api_trends():
    start_date = request.args.get("start_date", "")
    end_date = request.args.get("end_date", "")
    records = db.get_all_records()
    trends = build_emotion_trends(records, start_date=start_date, end_date=end_date)
    return jsonify(trends)


@app.route("/api/chat/status", methods=["GET"])
def api_chat_status():
    return jsonify(chatbot.get_status())


@app.route("/api/chat", methods=["POST"])
def api_chat():
    payload = request.get_json(silent=True) or {}
    message = str(payload.get("message", "")).strip()
    context_analysis = payload.get("context_analysis")
    if not isinstance(context_analysis, dict):
        context_analysis = None

    if not message:
        return jsonify({"error": "Please enter a message."}), 400
    if len(message) > 2000:
        return jsonify({"error": "Message is too long (maximum 2,000 characters)."}), 400

    try:
        response = chatbot.reply(message, context_analysis=context_analysis)
        return jsonify(response), 200
    except Exception:
        return jsonify({"error": "UX Assistant encountered an error generating a response."}), 500


@app.route("/api/history", methods=["GET"])
def api_history():
    search = request.args.get("search", "")
    emotion = request.args.get("emotion", "")
    feature = request.args.get("feature", "")
    source = request.args.get("source", "")
    date_from = request.args.get("date_from", "")
    date_to = request.args.get("date_to", "")
    records = db.get_history(
        search=search,
        emotion=emotion,
        feature=feature,
        source=source,
        date_from=date_from,
        date_to=date_to,
    )
    return jsonify({"count": len(records), "records": records})


@app.route("/api/history/clear", methods=["DELETE"])
def api_history_clear():
    deleted = db.clear_history()
    return jsonify({"message": f"Cleared {deleted} history record(s).", "deleted": deleted})


@app.route("/api/history/<int:record_id>", methods=["GET"])
def api_history_detail(record_id: int):
    record = db.get_feedback_by_id(record_id)
    if not record:
        return jsonify({"error": "Record not found."}), 404
    record["interpretation"] = build_feedback_interpretation(
        {
            "primary_emotion": record["primary_emotion"],
            "primary_probability": record["primary_probability"],
            "detected_emotions": record["detected_emotions"],
            "probabilities": record["probabilities"],
            "features": record["features"],
            "below_threshold_fallback": record["below_threshold_fallback"],
        }
    )
    return jsonify(record)


@app.route("/api/history/<int:record_id>", methods=["DELETE"])
def api_history_delete(record_id: int):
    deleted = db.delete_feedback(record_id)
    if not deleted:
        return jsonify({"error": "Record not found."}), 404
    return jsonify({"message": "Feedback record deleted successfully.", "id": record_id})


@app.route("/api/history/export", methods=["GET"])
def api_history_export():
    """Download stored feedback history as a CSV file."""
    records = db.get_all_records()
    output = io.StringIO()
    writer = csv.writer(output)
    header = [
        "ID",
        "Date",
        "Source",
        "Filename",
        "Feedback",
        "Primary Emotion",
        "Primary Probability (%)",
        "Detected Emotions",
        "Detected Features",
        "Feature-Emotion Mapping",
    ] + [f"{e} (%)" for e in Config.EMOTION_LABELS]
    writer.writerow(header)

    for r in records:
        mapping = "; ".join(
            f"{fe['feature']} ({fe['emotion']})" for fe in r.get("feature_emotions", [])
        )
        row = [
            r["id"],
            r["created_at"],
            r["source"],
            r.get("filename") or "",
            sanitize_csv_cell(r["feedback_text"]),
            r["primary_emotion"],
            r["primary_probability"],
            ", ".join(r["detected_emotions"]),
            ", ".join(r["features"]),
            mapping,
        ] + [r["probabilities"].get(e, 0.0) for e in Config.EMOTION_LABELS]
        writer.writerow(row)

    output.seek(0)
    return Response(
        output.getvalue().encode("utf-8-sig"),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=feedback_history_export.csv"},
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
