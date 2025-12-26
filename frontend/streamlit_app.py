"""
Streamlit dashboard for the Agent Evaluation & Testing Platform.
"""

import json
import os

# Add parent directory to path
import sys
from pathlib import Path
from typing import Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.benchmarking import BaselineManager, PerformanceTracker
from backend.evaluators import LLMJudgeEvaluator, MetricCalculator, SafetyChecker
from backend.models import BatchTestResult, TestSuite
from backend.storage import MetricsStorage, TestResultsDB
from backend.test_runner import BatchRunner

# Page configuration
st.set_page_config(page_title="Agent Evaluation Platform", layout="wide")

# Initialize session state
if "results_db" not in st.session_state:
    st.session_state.results_db = TestResultsDB()
if "metrics_storage" not in st.session_state:
    st.session_state.metrics_storage = MetricsStorage()
if "baseline_manager" not in st.session_state:
    st.session_state.baseline_manager = BaselineManager(st.session_state.results_db)
if "performance_tracker" not in st.session_state:
    st.session_state.performance_tracker = PerformanceTracker(
        st.session_state.metrics_storage, st.session_state.results_db
    )


def load_test_suite(file_path: str) -> Optional[TestSuite]:
    """Load a test suite from JSON file."""
    try:
        with open(file_path, "r") as f:
            data = json.load(f)
        return TestSuite(**data)
    except Exception as e:
        st.error(f"Error loading test suite: {e}")
        return None


def simple_agent_example(query: str) -> str:
    """Simple example agent function."""
    # This is a placeholder - in real usage, this would call your actual agent
    return f"Response to: {query}"


def main():
    st.title("Agent Evaluation & Testing Platform")
    st.markdown("Comprehensive testing and evaluation framework for AI agents")

    # Sidebar navigation
    page = st.sidebar.selectbox(
        "Navigation",
        [
            "Test Runner",
            "Results Dashboard",
            "Benchmarking",
            "A/B Testing",
            "Performance Tracking",
        ],
    )

    # API keys configuration
    st.sidebar.subheader("API Configuration")
    provider = st.sidebar.selectbox("Default Provider", ["OpenAI", "Anthropic", "Google"])
    
    api_key = st.sidebar.text_input(
        f"{provider} API Key", 
        type="password", 
        help=f"Required for LLM evaluation using {provider}"
    )
    
    if not api_key:
        env_key_name = {
            "OpenAI": "OPENAI_API_KEY",
            "Anthropic": "ANTHROPIC_API_KEY",
            "Google": "GEMINI_API_KEY"
        }.get(provider)
        api_key = os.getenv(env_key_name)
        if not api_key:
            st.sidebar.warning(f"Enter your {provider} API key to use LLM evaluation")

    if page == "Test Runner":
        show_test_runner(provider.lower(), api_key)
    elif page == "Results Dashboard":
        show_results_dashboard()
    elif page == "Benchmarking":
        show_benchmarking(provider.lower(), api_key)
    elif page == "A/B Testing":
        show_ab_testing(provider.lower(), api_key)
    elif page == "Performance Tracking":
        show_performance_tracking()


def show_test_runner(default_provider: str, api_key: Optional[str]):
    """Test Runner page."""
    st.header("Test Runner")

    # Test suite selection
    st.subheader("Test Suite")

    # Load test suite from file
    test_suite_file = st.file_uploader("Upload Test Suite (JSON)", type=["json"])

    if test_suite_file:
        test_suite_data = json.load(test_suite_file)
        test_suite = TestSuite(**test_suite_data)

        st.success(f"Loaded test suite: {test_suite.name}")
        st.write(f"**Description:** {test_suite.description or 'No description'}")
        st.write(f"**Test Cases:** {len(test_suite.test_cases)}")

        # Display test cases
        with st.expander("View Test Cases"):
            for i, test_case in enumerate(test_suite.test_cases, 1):
                st.write(f"**{i}. {test_case.name}**")
                st.write(f"   Query: {test_case.query}")
                if test_case.expected_metrics:
                    st.write(f"   Expected Metrics: {test_case.expected_metrics}")

        # Agent function input
        st.subheader("Agent Configuration")
        agent_type = st.selectbox("Agent Type", ["Simple Example", "Custom Function"])

        agent_function = simple_agent_example
        if agent_type == "Custom Function":
            st.warning(
                "Custom function support coming soon. Using example agent for now."
            )

        # Execution options
        st.subheader("Execution Options")
        col1, col2, col3 = st.columns(3)
        with col1:
            evaluate = st.checkbox("LLM Evaluation", value=True)
        with col2:
            check_safety = st.checkbox("Safety Checks", value=True)
        with col3:
            calculate_metrics = st.checkbox("Calculate Metrics", value=True)

        col1, col2 = st.columns(2)
        with col1:
            eval_provider = st.selectbox(
                "Provider", 
                ["OpenAI", "Anthropic", "Google"], 
                index=["openai", "anthropic", "google"].index(default_provider)
            )
        with col2:
            models = {
                "OpenAI": ["gpt-4", "gpt-4-turbo", "gpt-3.5-turbo"],
                "Anthropic": ["claude-3-opus-20240229", "claude-3-sonnet-20240229", "claude-3-haiku-20240307"],
                "Google": ["gemini-1.5-pro", "gemini-1.5-flash", "gemini-pro"]
            }
            model_name = st.selectbox("Model for Evaluation", models[eval_provider])

        # Run tests
        if st.button("Run Test Suite", type="primary"):
            if not api_key:
                st.error(f"{eval_provider} API key is required for LLM evaluation")
                return

            with st.spinner("Running tests..."):
                # Create evaluators
                llm_judge = (
                    LLMJudgeEvaluator(
                        provider=eval_provider.lower(), 
                        model_name=model_name, 
                        api_key=api_key
                    )
                    if evaluate
                    else None
                )
                metric_calculator = MetricCalculator() if calculate_metrics else None
                safety_checker = (
                    SafetyChecker(
                        provider=eval_provider.lower(), 
                        model_name=model_name, 
                        api_key=api_key
                    )
                    if check_safety
                    else None
                )

                # Create runner
                runner = BatchRunner(
                    agent_function=agent_function,
                    llm_judge=llm_judge,
                    metric_calculator=metric_calculator,
                    safety_checker=safety_checker,
                    model_name=model_name,
                )

                # Run suite
                batch_result = runner.run_suite(
                    test_suite,
                    evaluate=evaluate,
                    check_safety=check_safety,
                    calculate_metrics=calculate_metrics,
                )

                # Save results
                filepath = st.session_state.results_db.save_results(batch_result)
                st.session_state.last_batch_result = batch_result

                # Record metrics
                st.session_state.performance_tracker.record_metrics(
                    batch_result, model_name=model_name
                )

                st.success(f"Tests completed! Results saved to {filepath}")

                # Display results
                display_batch_results(batch_result)


def display_batch_results(batch_result: BatchTestResult):
    """Display batch test results."""
    st.subheader("Test Results Summary")

    # Summary metrics
    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        st.metric("Total Tests", batch_result.total_tests)
    with col2:
        st.metric(
            "Passed",
            batch_result.passed,
            delta=f"{batch_result.passed / batch_result.total_tests * 100:.1f}%",
        )
    with col3:
        st.metric("Failed", batch_result.failed)
    with col4:
        st.metric("Errors", batch_result.errors)
    with col5:
        st.metric("Execution Time", f"{batch_result.total_execution_time:.2f}s")

    # Average scores
    if batch_result.average_scores:
        st.subheader("Average Scores")
        scores_df = pd.DataFrame([batch_result.average_scores])
        st.dataframe(scores_df, use_container_width=True)

        # Visualize scores
        fig = go.Figure(
            data=[
                go.Bar(
                    x=list(batch_result.average_scores.keys()),
                    y=list(batch_result.average_scores.values()),
                )
            ]
        )
        fig.update_layout(title="Average Evaluation Scores", yaxis_title="Score")
        st.plotly_chart(fig, use_container_width=True)

    # Individual test results
    st.subheader("Individual Test Results")
    results_data = []
    for result in batch_result.test_results:
        results_data.append(
            {
                "Test Case": result.test_case_name,
                "Status": result.status.value,
                "Execution Time": f"{result.execution_time:.2f}s",
                "Overall Score": result.evaluation_result.scores.get("overall", "N/A")
                if result.evaluation_result
                else "N/A",
            }
        )

    results_df = pd.DataFrame(results_data)
    st.dataframe(results_df, use_container_width=True)

    # Detailed results
    with st.expander("View Detailed Results"):
        for result in batch_result.test_results:
            st.write(f"**{result.test_case_name}** - {result.status.value}")
            if result.evaluation_result:
                st.write(f"Query: {result.evaluation_result.query}")
                st.write(f"Response: {result.evaluation_result.response[:200]}...")
                st.write(f"Scores: {result.evaluation_result.scores}")
            if result.error_message:
                st.error(f"Error: {result.error_message}")


def show_results_dashboard():
    """Results Dashboard page."""
    st.header("Results Dashboard")

    # Load saved results
    results_dir = Path("data/test_results/results")
    if results_dir.exists():
        result_files = list(results_dir.glob("*.json"))

        if result_files:
            selected_file = st.selectbox(
                "Select Results File", result_files, format_func=lambda x: x.name
            )

            if selected_file:
                batch_result = st.session_state.results_db.load_results(
                    str(selected_file)
                )
                display_batch_results(batch_result)
        else:
            st.info("No test results found. Run some tests first!")
    else:
        st.info("No test results directory found. Run some tests first!")


def show_benchmarking(default_provider: str, api_key: Optional[str]):
    """Benchmarking page."""
    st.header("Benchmarking")

    tab1, tab2, tab3 = st.tabs(["Create Baseline", "Compare Models", "View Baselines"])

    with tab1:
        st.subheader("Create Baseline")
        st.info("Run a test suite first, then create a baseline from the results.")

        # Get latest results
        suite_id = st.text_input("Test Suite ID")
        if suite_id and st.button("Create Baseline"):
            latest_result = st.session_state.results_db.get_latest_results(suite_id)
            if latest_result:
                baseline_name = st.text_input(
                    "Baseline Name", value=f"Baseline for {suite_id}"
                )
                if st.button("Create"):
                    baseline = st.session_state.baseline_manager.create_baseline(
                        latest_result, name=baseline_name
                    )
                    st.success(f"Baseline created: {baseline.id}")
            else:
                st.warning(f"No results found for suite: {suite_id}")

    with tab2:
        st.subheader("Compare Models")
        st.info(
            "Model comparison feature - upload test suite and select models to compare."
        )

    with tab3:
        st.subheader("View Baselines")
        baselines = st.session_state.baseline_manager.list_baselines()
        if baselines:
            for baseline in baselines:
                with st.expander(f"{baseline.name} ({baseline.id})"):
                    st.write(f"**Test Suite:** {baseline.test_suite_id}")
                    st.write(f"**Metrics:** {baseline.metrics}")
        else:
            st.info("No baselines created yet.")


def show_ab_testing(default_provider: str, api_key: Optional[str]):
    """A/B Testing page."""
    st.header("A/B Testing")
    st.info("A/B testing feature - compare different agent configurations.")

    st.subheader("Create Experiment")
    experiment_name = st.text_input("Experiment Name")
    test_suite_file = st.file_uploader("Upload Test Suite", type=["json"])

    if test_suite_file and experiment_name:
        models_list = ["gpt-4", "gpt-4-turbo", "gpt-3.5-turbo", "claude-3-opus-20240229", "claude-3-sonnet-20240229", "gemini-1.5-pro", "gemini-1.5-flash"]
        
        st.write("**Variant A Configuration**")
        st.selectbox("Model A", models_list, key="model_a")

        st.write("**Variant B Configuration**")
        st.selectbox("Model B", models_list, key="model_b")

        if st.button("Run A/B Test"):
            st.info("A/B testing execution coming soon!")


def show_performance_tracking():
    """Performance Tracking page."""
    st.header("Performance Tracking")

    suite_id = st.text_input("Test Suite ID")
    metric_name = st.selectbox(
        "Metric", ["overall", "accuracy", "relevance", "completeness", "pass_rate"]
    )
    days = st.slider("Days to Look Back", 1, 90, 30)

    if suite_id and st.button("View Trends"):
        trends = st.session_state.performance_tracker.get_trends(
            suite_id, metric_name, days
        )

        if trends:
            df = pd.DataFrame(trends)
            df["timestamp"] = pd.to_datetime(df["timestamp"])

            fig = px.line(
                df, x="timestamp", y="value", title=f"{metric_name} Over Time"
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info(f"No trend data found for {suite_id}")


if __name__ == "__main__":
    main()
