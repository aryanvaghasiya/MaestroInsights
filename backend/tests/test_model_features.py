from unittest import TestCase

from app.services.model_features import FEATURE_COLUMNS, flatten_model_features, model_feature_vector


class ModelFeatureTests(TestCase):
    def test_flattens_nested_features(self) -> None:
        features = {
            "duration_seconds": 12.5,
            "tempo_bpm": 120,
            "drum_present": True,
            "estimated_key": {"name": "C minor", "confidence": 0.12},
            "pitch_class_histogram": [0.5, 0.5],
        }

        flat = flatten_model_features(features)

        self.assertEqual(flat["drum_present"], 1.0)
        self.assertEqual(flat["estimated_key_root"], 0.0)
        self.assertEqual(flat["estimated_key_is_minor"], 1.0)
        self.assertEqual(flat["pitch_class_0"], 0.5)
        self.assertEqual(flat["pitch_class_11"], 0.0)
        self.assertEqual(len(model_feature_vector(features)), len(FEATURE_COLUMNS))
