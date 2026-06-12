from __future__ import annotations

import os
from pathlib import Path

from .model_features import flatten_model_features


def predict_genre(features: dict) -> dict:
    model_path = Path(os.getenv("GENRE_MODEL_PATH", "../data/models/genre_classifier.joblib"))
    if not model_path.exists():
        return {
            "label": "untrained",
            "confidence": 0.0,
            "status": "model_not_trained",
            "details": "Run the Midiexplorer label preparation and training pipeline to enable predictions.",
        }

    try:
        import joblib
    except ImportError:
        return {
            "label": "unavailable",
            "confidence": 0.0,
            "status": "joblib_missing",
            "details": "joblib is required to load the serialized genre model.",
        }

    model_bundle = joblib.load(model_path)
    feature_names = model_bundle["feature_names"]
    model = model_bundle["model"]
    flat_features = flatten_model_features(features)
    vector = [[flat_features.get(name, 0.0) for name in feature_names]]
    label = model.predict(vector)[0]

    confidence = 0.0
    if hasattr(model, "predict_proba"):
        confidence = float(max(model.predict_proba(vector)[0]))

    return {
        "label": str(label),
        "confidence": round(confidence, 4),
        "status": "ok",
        "details": "Prediction produced by serialized classical ML model.",
    }
