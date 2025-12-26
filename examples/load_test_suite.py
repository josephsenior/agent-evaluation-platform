"""
Example of loading and running a test suite from JSON file.
"""

import json
import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.evaluators import LLMJudgeEvaluator, MetricCalculator, SafetyChecker
from backend.models import TestSuite
from backend.test_runner import BatchRunner


def simple_agent(query: str) -> str:
    """Simple example agent function."""
    return f"Response to: {query}"


def main():
    """Load and run a test suite from JSON."""
    print("=" * 70)
    print("Agent Evaluation Platform - Load Test Suite Example")
    print("=" * 70)

    # Get API key from any provider
    api_key = os.getenv("OPENAI_API_KEY") or os.getenv("ANTHROPIC_API_KEY") or os.getenv("GEMINI_API_KEY")
    provider = "openai" if os.getenv("OPENAI_API_KEY") else ("anthropic" if os.getenv("ANTHROPIC_API_KEY") else "google")
    
    if not api_key:
        print("Warning: No API keys set (OPENAI_API_KEY, ANTHROPIC_API_KEY, or GEMINI_API_KEY).")
        return

    # Load test suite
    test_suite_path = (
        Path(__file__).parent.parent / "tests" / "test_cases" / "example_suite.json"
    )

    if not test_suite_path.exists():
        print(f"Error: Test suite not found at {test_suite_path}")
        return

    with open(test_suite_path, "r") as f:
        test_suite_data = json.load(f)

    test_suite = TestSuite(**test_suite_data)

    print(f"\nLoaded test suite: {test_suite.name}")
    print(f"Description: {test_suite.description}")
    print(f"Test cases: {len(test_suite.test_cases)}")

    # Create evaluators
    llm_judge = LLMJudgeEvaluator(provider=provider, model_name="gpt-4" if provider == "openai" else "claude-3-opus" if provider == "anthropic" else "gemini-pro", api_key=api_key)
    metric_calculator = MetricCalculator()
    safety_checker = SafetyChecker(provider=provider, model_name="gpt-4" if provider == "openai" else "claude-3-opus" if provider == "anthropic" else "gemini-pro", api_key=api_key)

    # Create runner
    runner = BatchRunner(
        agent_function=simple_agent,
        llm_judge=llm_judge,
        metric_calculator=metric_calculator,
        safety_checker=safety_checker,
        model_name="gpt-4",
    )

    # Run test suite
    print("\nExecuting tests...")
    batch_result = runner.run_suite(test_suite)

    # Display results
    print("\n" + "=" * 70)
    print("TEST RESULTS")
    print("=" * 70)
    print(f"Total Tests: {batch_result.total_tests}")
    print(f"Passed: {batch_result.passed}")
    print(f"Failed: {batch_result.failed}")
    print(f"Errors: {batch_result.errors}")

    if batch_result.average_scores:
        print("\nAverage Scores:")
        for metric, score in batch_result.average_scores.items():
            print(f"  {metric}: {score:.2f}")


if __name__ == "__main__":
    main()
