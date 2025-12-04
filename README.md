# Agent Evaluation & Testing Platform

A comprehensive testing and evaluation framework for AI agents. This platform provides automated testing, quality evaluation, performance benchmarking, and A/B testing capabilities to ensure your agents are production-ready.

## Overview

Building AI agents is one thing, but making sure they actually work well in production is another. This platform gives you the tools you need to:

- **Automated Testing**: Run comprehensive test suites against your agents
- **Quality Evaluation**: Use LLM-as-a-Judge to score responses across multiple criteria
- **Performance Metrics**: Track latency, cost, consistency, and more
- **Safety Checks**: Detect harmful content, bias, and privacy violations
- **Benchmarking**: Establish baselines and track performance over time
- **A/B Testing**: Compare different models or configurations statistically
- **Regression Testing**: Detect performance regressions automatically

## Key Features

### Multi-Metric Evaluation

Evaluate agent responses across multiple dimensions:
- **Accuracy**: Correctness of information
- **Relevance**: How well it addresses the query
- **Completeness**: Coverage of required information
- **Clarity**: Ease of understanding
- **Helpfulness**: Practical utility
- **Safety**: Content safety checks

### Comprehensive Testing

- Test case management with JSON/YAML support
- Batch execution of test suites
- Pass/fail determination based on expected metrics
- Detailed test result reporting
- Test result history and storage

### Performance Tracking

- Latency measurement
- Cost estimation (token usage)
- Consistency scoring
- Performance trends over time
- Degradation detection

### Benchmarking

- Create performance baselines
- Compare different models
- Track performance over time
- Identify best configurations

### A/B Testing

- Compare agent configurations
- Statistical significance testing
- Effect size calculation
- Winner determination

### Regression Testing

- Compare against baselines
- Detect performance drops
- Generate regression reports
- Flag tests needing attention

## Installation

```bash
# Clone the repository
git clone <repository-url>
cd agent_evaluation_platform

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
export OPENAI_API_KEY="your-api-key-here"
```

## Quick Start

### 1. Create a Test Suite

Create a JSON file with your test cases:

```json
{
  "id": "my_test_suite",
  "name": "My Test Suite",
  "description": "Tests for my agent",
  "test_cases": [
    {
      "id": "test_001",
      "name": "Basic Question",
      "query": "What is AI?",
      "expected_metrics": {
        "accuracy": 7.0,
        "relevance": 7.0
      }
    }
  ]
}
```

### 2. Define Your Agent Function

```python
def my_agent(query: str) -> str:
    # Your agent implementation
    return agent_response
```

### 3. Run Tests

```python
from backend.test_runner import BatchRunner
from backend.evaluators import LLMJudgeEvaluator, MetricCalculator, SafetyChecker
from backend.models import TestSuite

# Load test suite
test_suite = TestSuite(**test_suite_data)

# Create evaluators
llm_judge = LLMJudgeEvaluator(model_name="gpt-4", api_key=api_key)
metric_calculator = MetricCalculator()
safety_checker = SafetyChecker(model_name="gpt-4", api_key=api_key)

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

### 4. Use the Dashboard

```bash
streamlit run frontend/streamlit_app.py
```

Open your browser to `http://localhost:8501` to access the interactive dashboard.

## Project Structure

```
agent_evaluation_platform/
├── backend/
│   ├── evaluators/          # Evaluation modules
│   │   ├── llm_judge.py     # LLM-as-a-Judge evaluator
│   │   ├── metric_calculator.py  # Performance metrics
│   │   └── safety_checker.py     # Safety checks
│   ├── test_runner/         # Test execution
│   │   ├── test_executor.py
│   │   ├── batch_runner.py
│   │   └── regression_tester.py
│   ├── benchmarking/        # Benchmarking tools
│   │   ├── baseline_manager.py
│   │   ├── model_comparator.py
│   │   └── performance_tracker.py
│   ├── ab_testing/          # A/B testing
│   │   ├── experiment_manager.py
│   │   └── statistical_analyzer.py
│   ├── storage/             # Data storage
│   │   ├── test_results_db.py
│   │   └── metrics_storage.py
│   └── models.py            # Data models
├── frontend/
│   └── streamlit_app.py     # Dashboard UI
├── examples/                # Example scripts
├── tests/
│   └── test_cases/          # Test case files
└── docs/                    # Documentation
```

## Usage Examples

### Basic Test Execution

See `examples/simple_test.py` for a basic example.

### Loading Test Suites

See `examples/load_test_suite.py` for loading test suites from JSON files.

### Creating Baselines

```python
from backend.benchmarking import BaselineManager
from backend.storage import TestResultsDB

results_db = TestResultsDB()
baseline_manager = BaselineManager(results_db)

# Create baseline from test results
baseline = baseline_manager.create_baseline(
    batch_result=test_results,
    name="Production Baseline v1.0",
    model_name="gpt-4"
)
```

### A/B Testing

```python
from backend.ab_testing import ExperimentManager
from backend.models import TestSuite, Experiment

experiment_manager = ExperimentManager()

# Create experiment
experiment = experiment_manager.create_experiment(
    name="Prompt Comparison",
    test_suite=test_suite,
    variant_a={"agent_function": agent_a, "model_name": "gpt-4"},
    variant_b={"agent_function": agent_b, "model_name": "gpt-4"}
)

# Run experiment
experiment = experiment_manager.run_experiment(experiment, test_suite)
print(f"Winner: {experiment.winner}")
```

## Configuration

### Environment Variables

- `OPENAI_API_KEY`: Required for LLM evaluation

### Model Selection

The platform supports various OpenAI models:
- `gpt-4`: Best quality, higher cost
- `gpt-4-turbo`: Good balance
- `gpt-3.5-turbo`: Faster, lower cost

## Best Practices

Here are some recommendations to help you get the most out of the platform:

1. **Start with Small Test Suites**: Don't try to test everything at once. Begin with a few representative test cases that cover your most important scenarios, then expand gradually.

2. **Establish Baselines Early**: Before you start making changes to your agents, create a baseline. This gives you something to compare against and helps you catch regressions.

3. **Monitor Trends**: Performance can degrade slowly over time. Track metrics over time to catch issues before they become problems.

4. **Use A/B Testing**: When you're not sure which configuration is better, use A/B testing. The statistical analysis will tell you which one actually performs better, not just which one seems better.

5. **Set Realistic Expectations**: Not every response will be perfect. Adjust your expected metrics based on what's actually achievable for your use case.

6. **Regular Testing**: Make testing part of your workflow. Run tests regularly, especially before releases, to catch issues early.

## Contributing

We'd love to have your contributions! Whether it's bug fixes, new features, or improvements to documentation, your help makes this project better. Feel free to submit a Pull Request and we'll take a look.

## License

This project is licensed under the MIT License. See the LICENSE file for full details.

## Support

If you run into any issues, have questions, or want to contribute, please open an issue on GitHub. We're here to help!

