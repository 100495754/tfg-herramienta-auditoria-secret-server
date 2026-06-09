import unittest

from ruleBasedDetector import RuleBasedDetector


class TestRuleBasedDetector(unittest.TestCase):

    def make_log(self, timestamp="2026-05-13T10:00:00Z"):
        return {
            "timestamp": timestamp,
            "actor": {
                "name": "ccog",
                "ip": "192.168.1.10",
            },
            "event": {
                "severity": 5,
                "code": 1001,
                "action": "SECRET - VIEW",
                "category": "secret_access",
            },
            "resource": {
                "name": "prueba",
                "type": "Secret",
                "id": 20898,
            },
        }

    def test_blacklist_returns_maximum_risk(self):
        detector = RuleBasedDetector()
        detector.load_blacklist({
            "IP": ["192.168.1.10"],
            "USER": [],
            "SECRET_NAME": [],
        })

        risk = detector.detect(self.make_log())

        self.assertEqual(risk, 1.0)

    def test_whitelist_returns_zero_risk(self):
        detector = RuleBasedDetector()
        detector.load_whitelist({
            "IP": [],
            "USER": ["ccog"],
            "SECRET_NAME": [],
        })

        risk = detector.detect(self.make_log(timestamp="2026-05-16T23:00:00Z"))

        self.assertEqual(risk, 0.0)

    def test_outside_business_hours_adds_risk(self):
        detector = RuleBasedDetector({
            "hora_start": "08:00",
            "hora_end": "18:00",
        })

        risk = detector.detect(self.make_log(timestamp="2026-05-13T23:00:00Z"))

        self.assertEqual(risk, 0.5)

    def test_weekend_adds_risk(self):
        detector = RuleBasedDetector({
            "hora_start": "08:00",
            "hora_end": "18:00",
        })

        # 2026-05-16 es sábado
        risk = detector.detect(self.make_log(timestamp="2026-05-16T10:00:00Z"))

        self.assertEqual(risk, 0.5)

    def test_dynamic_rule_adds_configured_risk(self):
        detector = RuleBasedDetector()
        detector.load_dynamic_rules([
            {
                "name": "High severity secret event",
                "field_to_check": "event.severity",
                "operator": ">=",
                "target_value": 5,
                "risk_score": 0.4,
                "is_active": True,
            }
        ])

        risk = detector.detect(self.make_log())

        self.assertEqual(risk, 0.4)

    def test_inactive_dynamic_rule_is_ignored(self):
        detector = RuleBasedDetector()
        detector.load_dynamic_rules([
            {
                "name": "Inactive rule",
                "field_to_check": "event.severity",
                "operator": ">=",
                "target_value": 1,
                "risk_score": 0.9,
                "is_active": False,
            }
        ])

        risk = detector.detect(self.make_log())

        self.assertEqual(risk, 0.0)

    def test_contains_any_operator_detects_keyword(self):
        detector = RuleBasedDetector()
        detector.load_dynamic_rules([
            {
                "name": "Privileged secret name",
                "field_to_check": "resource.name",
                "operator": "contains_any",
                "target_value": ["pru", "admin"],
                "risk_score": 0.3,
                "is_active": True,
            }
        ])

        risk = detector.detect(self.make_log())

        self.assertEqual(risk, 0.3)


if __name__ == "__main__":
    unittest.main(verbosity=2)