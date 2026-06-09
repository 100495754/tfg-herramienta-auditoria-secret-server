import os
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

import mlDetector
from mlDetector import MLDetector


class TestMLDetector(unittest.TestCase):

    def test_predict_without_model_returns_neutral_result(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            model_path = os.path.join(tmpdir, "model.pkl")

            with patch.object(mlDetector, "MODEL_PATH", model_path):
                detector = MLDetector()

                score, is_anomaly = detector.predict([0.0, 0.0])

                self.assertEqual(score, 0.0)
                self.assertFalse(is_anomaly)

    def test_train_model_creates_model_and_metrics(self):
        rng = np.random.default_rng(42)

        normal_train = rng.normal(0, 0.5, size=(80, 2)).tolist()
        validation_normal = rng.normal(0, 0.5, size=(10, 2)).tolist()
        validation_outliers = rng.normal(8, 0.1, size=(10, 2)).tolist()
        test_rest = rng.normal(0, 0.5, size=(20, 2)).tolist()

        vectors = normal_train + validation_normal + validation_outliers + test_rest
        logs = [{"index": i} for i in range(len(vectors))]

        with tempfile.TemporaryDirectory() as tmpdir:
            model_path = os.path.join(tmpdir, "model.pkl")

            with patch.object(mlDetector, "MODEL_PATH", model_path):
                detector = MLDetector()
                model, metrics = detector.train_model(vectors, logs)

                self.assertIsNotNone(model)
                self.assertIsNotNone(detector.model)

                self.assertEqual(metrics["model_name"], "IsolationForest")
                self.assertEqual(metrics["status"], "trained")
                self.assertEqual(metrics["training_rows"], len(vectors))
                self.assertGreater(metrics["validation_rows"], 0)

                self.assertTrue(os.path.exists(model_path))

    def test_obvious_outlier_gets_lower_score_than_normal_point(self):
        rng = np.random.default_rng(42)

        normal_train = rng.normal(0, 0.5, size=(80, 2)).tolist()
        validation_normal = rng.normal(0, 0.5, size=(10, 2)).tolist()
        validation_outliers = rng.normal(8, 0.1, size=(10, 2)).tolist()
        test_rest = rng.normal(0, 0.5, size=(20, 2)).tolist()

        vectors = normal_train + validation_normal + validation_outliers + test_rest
        logs = [{"index": i} for i in range(len(vectors))]

        with tempfile.TemporaryDirectory() as tmpdir:
            model_path = os.path.join(tmpdir, "model.pkl")

            with patch.object(mlDetector, "MODEL_PATH", model_path):
                detector = MLDetector()
                detector.train_model(vectors, logs)

                normal_score, normal_is_anomaly = detector.predict([0.1, -0.1])
                outlier_score, outlier_is_anomaly = detector.predict([8.0, 8.0])

                self.assertGreater(normal_score, outlier_score)
                self.assertFalse(normal_is_anomaly)
                self.assertTrue(outlier_is_anomaly)


if __name__ == "__main__":
    unittest.main(verbosity=2)