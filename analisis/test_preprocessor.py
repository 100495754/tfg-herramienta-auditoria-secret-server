import unittest
import math
from datetime import datetime, timezone
from sklearn.preprocessing import RobustScaler

from dataPreprocessor import DataPreprocessor  

IDX = {
    "severity": 0,
    "event_code_freq": 1,
    "is_privileged_resource": 2,
    "actor_user_freq": 3,
    "actor_ip_freq": 4,
    "event_action_freq": 5,
    "event_category_freq": 6,
    "actor_subnet_freq": 7,
    "hour_sin": 8,
    "hour_cos": 9,
    "dow_sin": 10,
    "dow_cos": 11,
    "lag_seconds_log1p": 12,
    "event_velocity_5m": 13,
    "unique_secrets_5m": 14,
    "error_ratio_5m": 15,
    "event_velocity_30m": 16,
    "unique_secrets_30m": 17,
    "error_ratio_30m": 18,
    "event_velocity_60m": 19,
    "unique_secrets_60m": 20,
    "error_ratio_60m": 21,
}


class TestDataPreprocessorSingleLog(unittest.TestCase):

    def make_preprocessor(self):
        p = DataPreprocessor()
        p.scaler = None  
        return p

    def test_1_basic_privileged_login_vector_is_correct(self):
        """
        Comprueba:
        - extracción de severidad
        - frequency encoding conocido
        - detección de recurso privilegiado
        - codificación cíclica temporal
        - ventanas vacías en el primer evento
        """
        p = self.make_preprocessor()
        p.total_events = 10
        p.freq_maps = {
            "event_code": {"1001": 4, "1002": 1},
            "actor_name": {"carlos.m": 3, "ana.sec": 1},
            "actor_ip": {"192.168.1.10": 5, "10.0.0.5": 2},
            "event_action": {"USER - LOGIN": 4, "USER - LOGIN FAILED": 1},
            "event_category": {"authentication": 6, "secret_access": 2},
            "actor_subnet": {"192.168.1.0/24": 7, "10.0.0.0/24": 2},
        }

        log = {
            "timestamp": "2026-03-01T10:00:00Z",
            "actor": {
                "name": "carlos.m",
                "ip": "192.168.1.10"
            },
            "event": {
                "severity": 2,
                "code": 1001,
                "action": "USER - LOGIN",
                "category": "authentication"
            },
            "resource": {
                "resource_type": "Secret",
                "name": "win-admin-prod-01"
            }
        }

        vector = p.preprocess_log(log)
        print("\nVector test 1:", vector)

        ts = datetime.fromisoformat("2026-03-01T10:00:00+00:00").astimezone(timezone.utc)
        h = ts.hour
        d = ts.weekday()

        self.assertEqual(len(vector), 22)

        self.assertEqual(vector[IDX["severity"]], 2.0)
        self.assertAlmostEqual(vector[IDX["event_code_freq"]], (4 + 1) / (10 + 2))
        self.assertEqual(vector[IDX["is_privileged_resource"]], 1.0)
        self.assertAlmostEqual(vector[IDX["actor_user_freq"]], (3 + 1) / (10 + 2))
        self.assertAlmostEqual(vector[IDX["actor_ip_freq"]], (5 + 1) / (10 + 2))
        self.assertAlmostEqual(vector[IDX["event_action_freq"]], (4 + 1) / (10 + 2))
        self.assertAlmostEqual(vector[IDX["event_category_freq"]], (6 + 1) / (10 + 2))
        self.assertAlmostEqual(vector[IDX["actor_subnet_freq"]], (7 + 1) / (10 + 2))

        self.assertAlmostEqual(vector[IDX["hour_sin"]], math.sin(2 * math.pi * h / 24))
        self.assertAlmostEqual(vector[IDX["hour_cos"]], math.cos(2 * math.pi * h / 24))
        self.assertAlmostEqual(vector[IDX["dow_sin"]], math.sin(2 * math.pi * d / 7))
        self.assertAlmostEqual(vector[IDX["dow_cos"]], math.cos(2 * math.pi * d / 7))

        self.assertEqual(vector[IDX["lag_seconds_log1p"]], 0.0)

        self.assertEqual(vector[IDX["event_velocity_5m"]], 0.0)
        self.assertEqual(vector[IDX["unique_secrets_5m"]], 0.0)
        self.assertEqual(vector[IDX["error_ratio_5m"]], 0.0)

        self.assertEqual(vector[IDX["event_velocity_30m"]], 0.0)
        self.assertEqual(vector[IDX["unique_secrets_30m"]], 0.0)
        self.assertEqual(vector[IDX["error_ratio_30m"]], 0.0)

        self.assertEqual(vector[IDX["event_velocity_60m"]], 0.0)
        self.assertEqual(vector[IDX["unique_secrets_60m"]], 0.0)
        self.assertEqual(vector[IDX["error_ratio_60m"]], 0.0)

        self.assertEqual(len(p.user_history["carlos.m"]), 1)

    def test_2_unseen_categories_and_non_privileged_resource_are_correct(self):
        """
        Comprueba:
        - fallback a actor.user.name
        - Laplace smoothing para categorías no vistas
        - subnet /24 desconocida
        - recurso no privilegiado
        - codificación temporal correcta
        """
        p = self.make_preprocessor()
        p.total_events = 20
        p.freq_maps = {
            "event_code": {"2001": 8, "2002": 4},
            "actor_name": {"known.user": 10, "other.user": 5},
            "actor_ip": {"10.0.0.1": 7, "10.0.0.2": 3},
            "event_action": {"KNOWN ACTION": 9, "OTHER ACTION": 3},
            "event_category": {"known_category": 11, "other_category": 5},
            "actor_subnet": {"10.0.0.0/24": 10, "10.0.1.0/24": 4},
        }

        log = {
            "timestamp": "2026-03-02T03:00:00Z",
            "actor": {
                "user": {
                    "name": "new.user"
                },
                "ip": "8.8.8.8"
            },
            "event": {
                "severity": 4,
                "code": 9999,
                "action": "BRAND NEW ACTION",
                "category": "never_seen_category"
            },
            "resource": {
                "resource_type": "Folder",
                "name": "reporting-account"
            }
        }

        vector = p.preprocess_log(log)
        print("\nVector test 2:", vector)

        ts = datetime.fromisoformat("2026-03-02T03:00:00+00:00").astimezone(timezone.utc)
        h = ts.hour
        d = ts.weekday()

        unseen_freq = 1 / (20 + 2)

        self.assertEqual(len(vector), 22)

        self.assertEqual(vector[IDX["severity"]], 4.0)
        self.assertAlmostEqual(vector[IDX["event_code_freq"]], unseen_freq)
        self.assertEqual(vector[IDX["is_privileged_resource"]], 0.0)
        self.assertAlmostEqual(vector[IDX["actor_user_freq"]], unseen_freq)
        self.assertAlmostEqual(vector[IDX["actor_ip_freq"]], unseen_freq)
        self.assertAlmostEqual(vector[IDX["event_action_freq"]], unseen_freq)
        self.assertAlmostEqual(vector[IDX["event_category_freq"]], unseen_freq)
        self.assertAlmostEqual(vector[IDX["actor_subnet_freq"]], unseen_freq)

        self.assertAlmostEqual(vector[IDX["hour_sin"]], math.sin(2 * math.pi * h / 24))
        self.assertAlmostEqual(vector[IDX["hour_cos"]], math.cos(2 * math.pi * h / 24))
        self.assertAlmostEqual(vector[IDX["dow_sin"]], math.sin(2 * math.pi * d / 7))
        self.assertAlmostEqual(vector[IDX["dow_cos"]], math.cos(2 * math.pi * d / 7))

        self.assertEqual(vector[IDX["lag_seconds_log1p"]], 0.0)
        self.assertEqual(vector[IDX["event_velocity_5m"]], 0.0)
        self.assertEqual(vector[IDX["event_velocity_30m"]], 0.0)
        self.assertEqual(vector[IDX["event_velocity_60m"]], 0.0)

        self.assertEqual(len(p.user_history["new.user"]), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)