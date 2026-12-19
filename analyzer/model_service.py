import re
from typing import Any, Dict, List, Optional

import joblib
import numpy as np
import pandas as pd

from config import Config


def normalize_text(text: str) -> str:
    """Apply the same text normalization used in clean_dataset.py."""
    if text is None:
        return ""
    cleaned = str(text).lower().strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned


class EmotionModelService:
    """Loads and serves the existing trained scikit-learn multi-label emotion model."""

    def __init__(
        self,
        model_path=Config.MODEL_PATH,
        vectorizer_path=Config.VECTORIZER_PATH,
        thresholds_path=Config.THRESHOLDS_PATH,
        dataset_path=Config.DATASET_PATH,
        emotions: Optional[List[str]] = None,
    ):
        self.model_path = model_path
        self.vectorizer_path = vectorizer_path
        self.thresholds_path = thresholds_path
        self.dataset_path = dataset_path
        self.emotions = emotions or list(Config.EMOTION_LABELS)

        self.model = None
        self.vectorizer = None
        self.thresholds: Dict[str, float] = {}
        self._dataset_stats: Optional[Dict[str, Any]] = None

        self._load_artifacts()

    def _load_artifacts(self) -> None:
        if not self.model_path.exists():
            raise FileNotFoundError(f"Model file not found: {self.model_path}")
        if not self.vectorizer_path.exists():
            raise FileNotFoundError(f"Vectorizer file not found: {self.vectorizer_path}")

        self.model = joblib.load(self.model_path)
        self.vectorizer = joblib.load(self.vectorizer_path)

        if self.thresholds_path.exists():
            raw_thresholds = joblib.load(self.thresholds_path)
            self.thresholds = {
                emotion: round(float(raw_thresholds.get(emotion, 0.5)), 4)
                for emotion in self.emotions
            }
        else:
            self.thresholds = {emotion: 0.5 for emotion in self.emotions}

    def _format_prediction(self, raw_text: str, probs_row: np.ndarray) -> Dict[str, Any]:
        """Convert one probability vector into a structured prediction dict."""
        probabilities: Dict[str, float] = {}
        detected_emotions: List[str] = []

        for idx, emotion in enumerate(self.emotions):
            prob = float(probs_row[idx])
            probabilities[emotion] = round(prob * 100.0, 2)
            if prob >= self.thresholds.get(emotion, 0.5):
                detected_emotions.append(emotion)

        # Sort emotions by descending probability for UI display
        sorted_probabilities = dict(
            sorted(probabilities.items(), key=lambda item: item[1], reverse=True)
        )

        top_emotion = next(iter(sorted_probabilities))
        top_probability = sorted_probabilities[top_emotion]

        # If no label crossed its tuned threshold, mark primary as the top emotion
        # while keeping threshold_matched empty/transparent so nothing is invented.
        threshold_matched = list(detected_emotions)
        if not detected_emotions:
            detected_emotions = [top_emotion]
            primary_emotion = top_emotion
            below_threshold_fallback = True
        else:
            primary_emotion = max(
                detected_emotions, key=lambda e: probabilities[e]
            )
            below_threshold_fallback = False

        return {
            "text": raw_text,
            "normalized_text": normalize_text(raw_text),
            "probabilities": sorted_probabilities,
            "detected_emotions": detected_emotions,
            "threshold_matched_emotions": threshold_matched,
            "primary_emotion": primary_emotion,
            "primary_probability": probabilities[primary_emotion],
            "top_emotion": top_emotion,
            "top_probability": top_probability,
            "below_threshold_fallback": below_threshold_fallback,
        }

    def predict_one(self, text: str) -> Dict[str, Any]:
        """Predict emotions and probabilities for a single feedback string."""
        cleaned = normalize_text(text)
        if not cleaned:
            raise ValueError("Feedback text cannot be empty.")
        vector = self.vectorizer.transform([cleaned])
        probs = self.model.predict_proba(vector)[0]
        return self._format_prediction(text.strip(), probs)

    def predict_batch(self, texts: List[str]) -> List[Dict[str, Any]]:
        """Vectorized batch emotion prediction for CSV uploads and clause scoring."""
        if not texts:
            return []
        cleaned_list = [normalize_text(t) for t in texts]
        vectors = self.vectorizer.transform(cleaned_list)
        probs_matrix = self.model.predict_proba(vectors)
        return [
            self._format_prediction(str(raw).strip(), probs_matrix[i])
            for i, raw in enumerate(texts)
        ]

    def get_model_info(self) -> Dict[str, Any]:
        """Return real metadata and dataset counts (no invented evaluation metrics)."""
        if self._dataset_stats is None:
            stats: Dict[str, Any] = {
                "total_samples": 0,
                "emotion_counts": {},
                "available": False,
            }
            if self.dataset_path.exists():
                try:
                    df = pd.read_csv(self.dataset_path)
                    stats["total_samples"] = int(len(df))
                    stats["emotion_counts"] = {
                        emotion: int(df[emotion].sum())
                        for emotion in self.emotions
                        if emotion in df.columns
                    }
                    stats["available"] = True
                except Exception:
                    stats["available"] = False
            self._dataset_stats = stats

        vocab_size = len(getattr(self.vectorizer, "vocabulary_", {}))
        ngram_range = getattr(self.vectorizer, "ngram_range", (1, 1))

        return {
            "model_file": self.model_path.name,
            "vectorizer_file": self.vectorizer_path.name,
            "thresholds_file": self.thresholds_path.name,
            "algorithm": "OneVsRestClassifier(LogisticRegression, class_weight='balanced')",
            "vectorizer": f"TF-IDF ({ngram_range[0]}-{ngram_range[1]} grams, {vocab_size} features)",
            "emotions": self.emotions,
            "thresholds": self.thresholds,
            "dataset": self._dataset_stats,
        }
