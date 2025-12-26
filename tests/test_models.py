import unittest
from backend.models import EvaluationMetric, TestStatus

class TestModels(unittest.TestCase):
    def test_evaluation_metric_enum(self):
        self.assertEqual(EvaluationMetric.ACCURACY, "accuracy")
        self.assertEqual(EvaluationMetric.LATENCY, "latency")

    def test_test_status_enum(self):
        self.assertEqual(TestStatus.PASSED, "passed")
        self.assertEqual(TestStatus.FAILED, "failed")

if __name__ == "__main__":
    unittest.main()
