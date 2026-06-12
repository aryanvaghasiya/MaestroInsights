from __future__ import annotations

from .features import PITCH_NAMES


FEATURE_COLUMNS = [
    "duration_seconds",
    "tempo_bpm",
    "tempo_change_count",
    "instrument_count",
    "channel_count",
    "drum_present",
    "note_count",
    "note_density_per_second",
    "pitch_mean",
    "pitch_std",
    "pitch_range",
    "velocity_mean",
    "velocity_std",
    "note_duration_mean",
    "polyphony_estimate",
    "pitch_class_entropy",
    "pitch_class_perplexity",
    "estimated_key_confidence",
    "estimated_key_root",
    "estimated_key_is_minor",
    *[f"pitch_class_{index}" for index in range(12)],
]


def flatten_model_features(features: dict) -> dict[str, float]:
    key = features.get("estimated_key") or {}
    key_name = key.get("name", "unknown")
    root_name = key_name.split(" ", 1)[0] if key_name != "unknown" else ""
    root_index = PITCH_NAMES.index(root_name) if root_name in PITCH_NAMES else -1
    pitch_histogram = features.get("pitch_class_histogram") or []

    flat = {
        "duration_seconds": _number(features.get("duration_seconds")),
        "tempo_bpm": _number(features.get("tempo_bpm")),
        "tempo_change_count": _number(features.get("tempo_change_count")),
        "instrument_count": _number(features.get("instrument_count")),
        "channel_count": _number(features.get("channel_count")),
        "drum_present": 1.0 if features.get("drum_present") else 0.0,
        "note_count": _number(features.get("note_count")),
        "note_density_per_second": _number(features.get("note_density_per_second")),
        "pitch_mean": _number(features.get("pitch_mean")),
        "pitch_std": _number(features.get("pitch_std")),
        "pitch_range": _number(features.get("pitch_range")),
        "velocity_mean": _number(features.get("velocity_mean")),
        "velocity_std": _number(features.get("velocity_std")),
        "note_duration_mean": _number(features.get("note_duration_mean")),
        "polyphony_estimate": _number(features.get("polyphony_estimate")),
        "pitch_class_entropy": _number(features.get("pitch_class_entropy")),
        "pitch_class_perplexity": _number(features.get("pitch_class_perplexity")),
        "estimated_key_confidence": _number(key.get("confidence")),
        "estimated_key_root": float(root_index),
        "estimated_key_is_minor": 1.0 if "minor" in key_name else 0.0,
    }

    for index in range(12):
        flat[f"pitch_class_{index}"] = _number(pitch_histogram[index] if index < len(pitch_histogram) else 0)

    return flat


def model_feature_vector(features: dict) -> list[float]:
    flat = flatten_model_features(features)
    return [flat[column] for column in FEATURE_COLUMNS]


def _number(value: object) -> float:
    if value is None:
        return 0.0
    if isinstance(value, bool):
        return 1.0 if value else 0.0
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0
