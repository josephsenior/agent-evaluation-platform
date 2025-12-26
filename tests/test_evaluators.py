import unittest
import time
from backend.evaluators.metric_calculator import MetricCalculator

class TestMetricCalculator(unittest.TestCase):
    def setUp(self):
        self.calculator = MetricCalculator()

    def test_calculate_latency(self):
        start_time = time.time() - 2.0
        latency = self.calculator.calculate_latency(start_time)
        self.assertGreaterEqual(latency, 2.0)
        self.assertLess(latency, 2.1)

    def test_estimate_cost_gpt4(self):
        cost_info = self.calculator.estimate_cost("gpt-4", 1000, 1000)
        self.assertEqual(cost_info["input_tokens"], 1000)
        self.assertEqual(cost_info["output_tokens"], 1000)
        self.assertEqual(cost_info["total_tokens"], 2000)
        # gpt-4: input 0.03/1000, output 0.06/1000 -> 0.03 + 0.06 = 0.09
        self.assertAlmostEqual(cost_info["total_cost"], 0.09)

    def test_estimate_cost_unknown_model(self):
        # Should use default pricing
        cost_info = self.calculator.estimate_cost("unknown-model", 1000, 1000)
        # Default: input 0.01/1000, output 0.03/1000 -> 0.01 + 0.03 = 0.04
        self.assertAlmostEqual(cost_info["total_cost"], 0.04)

if __name__ == "__main__":
    unittest.main()
