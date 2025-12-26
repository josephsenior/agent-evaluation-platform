# Quick Start Guide

Get up and running with the Agent Evaluation & Testing Platform in minutes.

## Prerequisites

- Python 3.8+
- API keys for at least one provider:
    - **OpenAI** (for GPT models)
    - **Anthropic** (for Claude models)
    - **Google** (for Gemini models)
- pip package manager

## Installation

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up Environment

```bash
# On Linux/Mac
export OPENAI_API_KEY="sk-..."
export ANTHROPIC_API_KEY="sk-ant-..."
export GEMINI_API_KEY="your-gemini-key"

# On Windows (PowerShell)
$env:OPENAI_API_KEY="sk-..."
$env:ANTHROPIC_API_KEY="sk-ant-..."
$env:GEMINI_API_KEY="your-gemini-key"

# Or create a .env file with these keys
```

## Running with Docker

You can also run the platform using Docker and Docker Compose:

```bash
# Build and start the Streamlit app
docker-compose up --build
```

The app will be available at `http://localhost:8501`.

## Running Tests

To run the unit tests:

```bash
# Install pytest if not already installed
pip install pytest

# Run tests
export PYTHONPATH=$PYTHONPATH:.
pytest
```

## Quick Examples

### Example 1: Simple Test

Create a file `my_test.py`:

```python
import os
from backend.models import TestCase, TestSuite
from backend.test_runner import BatchRunner
from backend.evaluators import LLMJudgeEvaluator, MetricCalculator, SafetyChecker

# Define your agent
def my_agent(query: str) -> str:
    return f"Response to: {query}"

# Create a test case
test_case = TestCase(
    id="test_001",
    name="My First Test",
    query="What is AI?",
    expected_metrics={"accuracy": 7.0}
)

# Create test suite
test_suite = TestSuite(
    id="my_suite",
    name="My Test Suite",
    test_cases=[test_case]
)

# Create evaluators
llm_judge = LLMJudgeEvaluator(
    provider="openai", 
    model_name="gpt-4", 
    api_key=os.getenv("OPENAI_API_KEY")
)
metric_calculator = MetricCalculator()
safety_checker = SafetyChecker(
    provider="openai", 
    model_name="gpt-4", 
    api_key=os.getenv("OPENAI_API_KEY")
)

# Create runner
runner = BatchRunner(
    agent_function=my_agent,
    llm_judge=llm_judge,
    metric_calculator=metric_calculator,
    safety_checker=safety_checker
)

# Run tests
results = runner.run_suite(test_suite)
print(f"Passed: {results.passed}/{results.total_tests}")
```

Run it:

```bash
python my_test.py
```

### Example 2: Load Test Suite from JSON

1. Create `my_test_suite.json`:

```json
{
  "id": "my_suite",
  "name": "My Test Suite",
  "test_cases": [
    {
      "id": "test_001",
      "name": "Question 1",
      "query": "What is machine learning?",
      "expected_metrics": {
        "accuracy": 7.0,
        "relevance": 7.0
      }
    },
    {
      "id": "test_002",
      "name": "Question 2",
      "query": "Explain neural networks",
      "expected_metrics": {
        "accuracy": 8.0,
        "clarity": 7.0
      }
    }
  ]
}
```

2. Create `run_suite.py`:

```python
import json
import os
from backend.models import TestSuite
from backend.test_runner import BatchRunner
from backend.evaluators import LLMJudgeEvaluator, MetricCalculator, SafetyChecker

def my_agent(query: str) -> str:
    return f"Response to: {query}"

# Load test suite
with open("my_test_suite.json", "r") as f:
    test_suite = TestSuite(**json.load(f))

# Create evaluators
api_key = os.getenv("GEMINI_API_KEY")
llm_judge = LLMJudgeEvaluator(model_name="gpt-4", api_key=api_key)
metric_calculator = MetricCalculator()
safety_checker = SafetyChecker(model_name="gpt-4", api_key=api_key)

# Run tests
runner = BatchRunner(
    agent_function=my_agent,
    llm_judge=llm_judge,
    metric_calculator=metric_calculator,
    safety_checker=safety_checker
)

results = runner.run_suite(test_suite)
print(f"Results: {results.passed} passed, {results.failed} failed")
```

3. Run it:

```bash
python run_suite.py
```

### Example 3: Use the Dashboard

1. Start the Streamlit app:

```bash
streamlit run frontend/streamlit_app.py
```

2. Open your browser to `http://localhost:8501`

3. In the sidebar, enter your Gemini API key

4. Go to "Test Runner" page

5. Upload a test suite JSON file (use `tests/test_cases/example_suite.json` as an example)

6. Click "Run Test Suite"

7. View results in the dashboard

## Next Steps

### Create a Baseline

After running tests, create a baseline for comparison:

```python
from backend.benchmarking import BaselineManager
from backend.storage import TestResultsDB

results_db = TestResultsDB()
baseline_manager = BaselineManager(results_db)

# Assuming you have batch_result from previous test run
baseline = baseline_manager.create_baseline(
    batch_result=results,
    name="Initial Baseline",
    model_name="gpt-4"
)
```

### Run Regression Tests

Compare new results against baseline:

```python
from backend.test_runner import RegressionTester

regression_tester = RegressionTester(results_db=results_db)

regression_analysis = regression_tester.check_regression(
    current_results=new_results,
    baseline=baseline
)

if regression_analysis["has_regression"]:
    print("Regression detected!")
    print(regression_tester.generate_regression_report(regression_analysis))
```

### A/B Testing

Compare two agent configurations:

```python
from backend.ab_testing import ExperimentManager
from backend.models import TestSuite

experiment_manager = ExperimentManager()

experiment = experiment_manager.create_experiment(
    name="Model Comparison",
    test_suite=test_suite,
    variant_a={"agent_function": agent_a, "model_name": "gpt-4"},
    variant_b={"agent_function": agent_b, "model_name": "gpt-3.5-turbo"}
)

experiment = experiment_manager.run_experiment(experiment, test_suite)
print(f"Winner: {experiment.winner}")
```

## Tips

Here are some tips to help you get the most out of the platform:

1. **Start Small**: Don't try to test everything at once. Begin with just 2-3 test cases to get familiar with how the system works, then expand from there.

2. **Use Examples**: The `examples/` directory has working code you can reference. Don't be afraid to copy and modify these to fit your needs.

3. **Test Suite Format**: The example JSON format is a good template. You can start with that and customize it for your specific use case.

4. **API Key**: Make sure your Gemini API key is set correctly. Without it, the LLM evaluation won't work, though you can still run tests without evaluation if needed.

5. **Model Selection**: Start with `gpt-4` if you want the best evaluation quality, but feel free to switch to `gpt-3.5-turbo` if you need faster or cheaper testing.

## Common Issues

Here are some issues you might run into and how to fix them:

### "Gemini API key is required"

This usually means the API key isn't set up correctly. Make sure you've set the `GEMINI_API_KEY` environment variable, or pass it directly to the evaluators when creating them. You can check if it's set by running `echo $GEMINI_API_KEY` (Linux/Mac) or `echo $env:GEMINI_API_KEY` (Windows PowerShell).

### "No module named 'backend'"

This happens when Python can't find the backend modules. Make sure you're running your scripts from the project root directory (where the `backend` folder is). If you're running from a different location, you might need to adjust the Python path or use relative imports.

### Test failures

If your tests are failing unexpectedly, check a few things:
- Make sure your agent function actually returns a string (not None or some other type)
- Your expected metrics might be too strict - try lowering the thresholds to see if that helps
- Verify your API key has sufficient credits and isn't rate-limited

## Getting Help

- Check the `README.md` for detailed documentation
- Review `ARCHITECTURE.md` for system design
- Look at `examples/` for code examples
- Open an issue on GitHub for bugs or questions

## What's Next?

Now that you're up and running, here are some things you might want to try:

- Create comprehensive test suites that cover all the important scenarios for your agents
- Establish baselines early so you can track how performance changes over time
- Set up regular testing in your workflow - maybe run tests before each deployment
- Use A/B testing to compare different prompts or configurations and find what works best
- Monitor performance trends to catch any degradation before it becomes a problem

Good luck with your testing! If you have questions or run into issues, don't hesitate to reach out.


