"""Triage policy: assist the analyst, never auto-close a serious alert.

Loaded by path so the test does not import the XGBoost trainer.
"""

import importlib.util
import unittest
from pathlib import Path

_PATH = Path(__file__).resolve().parents[1] / "ml" / "triage.py"
_SPEC = importlib.util.spec_from_file_location("phantom_triage", _PATH)
_MODULE = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MODULE)
triage_alert = _MODULE.triage_alert


class TriageTests(unittest.TestCase):
    def test_critical_is_never_a_suppress_candidate(self):
        result = triage_alert(0.99, severity="critical")
        self.assertEqual(result["action"], "investigate")
        self.assertFalse(result["auto_closed"])

    def test_known_exploited_stays_with_a_person(self):
        result = triage_alert(0.95, severity="low", kev=True)
        self.assertEqual(result["action"], "investigate")

    def test_confident_low_severity_can_be_suppressed_by_a_person(self):
        result = triage_alert(0.93, severity="low", kev=False)
        self.assertEqual(result["action"], "suppress_candidate")
        self.assertFalse(result["auto_closed"])


if __name__ == "__main__":
    unittest.main()
