import unittest
from datetime import datetime, timezone, timedelta

from contextualRiskEvaluator import ContextualRiskEvaluator


class TestContextualRiskEvaluator(unittest.TestCase):

    def make_evaluator(self):
        return ContextualRiskEvaluator()

    def test_empty_context_returns_zero_risk(self):
        evaluator = self.make_evaluator()

        result = evaluator.evaluate({}, None)

        self.assertEqual(result["risk_score"], 0.0)
        self.assertEqual(result["factors"], [])

    def test_critical_folder_increases_risk(self):
        evaluator = self.make_evaluator()

        context = {
            "secret_metadata": {
                "payload": {
                    "id": 20898,
                    "name": "prueba",
                }
            },
            "folder": {
                "payload": {
                    "folderPath": "\\Produccion\\Domain Admins"
                }
            },
            "user": {
                "payload": {
                    "enabled": True
                }
            },
            "group_roles": {},
        }

        result = evaluator.evaluate({}, context)

        self.assertEqual(result["risk_score"], 0.75)
        self.assertEqual(result["factors"][0]["id"], "critical_folder")

    def test_autochange_disabled_adds_medium_risk(self):
        evaluator = self.make_evaluator()

        context = {
            "secret_metadata": {
                "payload": {
                    "id": 20898,
                    "autoChangeEnabled": False,
                }
            },
            "folder": None,
            "user": None,
            "group_roles": {},
        }

        result = evaluator.evaluate({}, context)

        self.assertEqual(result["risk_score"], 0.65)
        self.assertEqual(result["factors"][0]["id"], "autochange_disabled")

    def test_stale_password_adds_risk(self):
        evaluator = self.make_evaluator()

        old_date = (datetime.now(timezone.utc) - timedelta(days=200)).isoformat()

        context = {
            "secret_metadata": {
                "payload": {
                    "id": 20898,
                    "lastPasswordChangeDate": old_date,
                }
            },
            "folder": None,
            "user": None,
            "group_roles": {},
        }

        result = evaluator.evaluate({}, context)

        self.assertGreaterEqual(result["risk_score"], 0.70)
        self.assertEqual(result["factors"][0]["id"], "stale_password")

    def test_heartbeat_failed_adds_high_risk(self):
        evaluator = self.make_evaluator()

        context = {
            "secret_metadata": {
                "payload": {
                    "id": 20898,
                    "heartbeatStatus": "Failed",
                }
            },
            "folder": None,
            "user": None,
            "group_roles": {},
        }

        result = evaluator.evaluate({}, context)

        self.assertEqual(result["risk_score"], 0.80)
        self.assertEqual(result["factors"][0]["id"], "heartbeat_failed")

    def test_disabled_user_adds_critical_risk(self):
        evaluator = self.make_evaluator()

        context = {
            "secret_metadata": None,
            "folder": None,
            "user": {
                "payload": {
                    "id": 7,
                    "userName": "disabled.user",
                    "enabled": False,
                }
            },
            "group_roles": {},
        }

        result = evaluator.evaluate({}, context)

        self.assertEqual(result["risk_score"], 0.90)
        self.assertEqual(result["factors"][0]["id"], "disabled_user_activity")

    def test_admin_group_role_adds_risk(self):
        evaluator = self.make_evaluator()

        context = {
            "secret_metadata": None,
            "folder": None,
            "user": None,
            "group_roles": {
                "10": [
                    {
                        "payload": {
                            "group_id": 10,
                            "role_id": 1,
                            "role_name": "Secret Server Administrator",
                        }
                    }
                ]
            },
        }

        result = evaluator.evaluate({}, context)

        self.assertEqual(result["risk_score"], 0.60)
        self.assertEqual(result["factors"][0]["id"], "admin_group_role")


if __name__ == "__main__":
    unittest.main(verbosity=2)