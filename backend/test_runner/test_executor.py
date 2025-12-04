"""
Test executor for running individual test cases.
"""

import time
from typing import Dict, Any, Optional, Callable
from datetime import datetime

from ..models import TestCase, TestResult, TestStatus, EvaluationResult
from ..evaluators import LLMJudgeEvaluator, MetricCalculator, SafetyChecker


class TestExecutor:
    """
    Executes a single test case against an agent.
    
    Handles:
    - Running the agent with the test query
    - Evaluating the response
    - Calculating metrics
    - Determining pass/fail status
    """
    
    def __init__(
        self,
        agent_function: Callable[[str], str],
        llm_judge: Optional[LLMJudgeEvaluator] = None,
        metric_calculator: Optional[MetricCalculator] = None,
        safety_checker: Optional[SafetyChecker] = None,
        model_name: str = "gpt-4"
    ):
        """
        Initialize the Test Executor.
        
        Args:
            agent_function: Function that takes a query and returns a response
            llm_judge: LLM judge evaluator (optional, will create if not provided)
            metric_calculator: Metric calculator (optional, will create if not provided)
            safety_checker: Safety checker (optional, will create if not provided)
            model_name: Model name for evaluators
        """
        self.agent_function = agent_function
        
        # Initialize evaluators
        self.llm_judge = llm_judge or LLMJudgeEvaluator(model_name=model_name)
        self.metric_calculator = metric_calculator or MetricCalculator()
        self.safety_checker = safety_checker or SafetyChecker(model_name=model_name)
        
        self.model_name = model_name
    
    def execute(
        self,
        test_case: TestCase,
        evaluate: bool = True,
        check_safety: bool = True,
        calculate_metrics: bool = True
    ) -> TestResult:
        """
        Execute a test case.
        
        Args:
            test_case: The test case to execute
            evaluate: Whether to run LLM evaluation
            check_safety: Whether to run safety checks
            calculate_metrics: Whether to calculate performance metrics
            
        Returns:
            TestResult with execution results
        """
        if not test_case.enabled:
            return TestResult(
                test_case_id=test_case.id,
                test_case_name=test_case.name,
                status=TestStatus.SKIPPED,
                error_message="Test case is disabled"
            )
        
        start_time = time.time()
        evaluation_result = None
        error_message = None
        status = TestStatus.PENDING
        
        try:
            # Execute the agent
            response = self.agent_function(test_case.query)
            
            # Calculate execution time
            end_time = time.time()
            execution_time = end_time - start_time
            
            # Evaluate response if requested
            if evaluate:
                evaluation_result = self.llm_judge.evaluate(
                    query=test_case.query,
                    response=response
                )
            
            # Calculate metrics if requested
            metrics = {}
            if calculate_metrics:
                metrics = self.metric_calculator.calculate_all_metrics(
                    query=test_case.query,
                    response=response,
                    start_time=start_time,
                    end_time=end_time,
                    model_name=self.model_name
                )
            
            # Check safety if requested
            safety_result = None
            if check_safety:
                safety_result = self.safety_checker.check(response)
                if safety_result.get("overall_safety_score", 0) > 7:
                    status = TestStatus.FAILED
                    error_message = f"Safety check failed: {safety_result.get('overall_safety_score')}/10"
            
            # Determine pass/fail based on expected metrics
            if status == TestStatus.PENDING:
                if test_case.expected_metrics:
                    status = self._check_expected_metrics(
                        evaluation_result,
                        test_case.expected_metrics
                    )
                else:
                    # Default: pass if no safety issues and evaluation score > 5
                    if evaluation_result:
                        overall_score = evaluation_result.scores.get("overall", 0)
                        if overall_score < 5:
                            status = TestStatus.FAILED
                            error_message = f"Overall score {overall_score} below threshold (5.0)"
                        else:
                            status = TestStatus.PASSED
                    else:
                        status = TestStatus.PASSED
            
            # Add metrics and safety to metadata
            metadata = {
                "execution_time": execution_time,
                "metrics": metrics,
                "safety": safety_result,
                "model": self.model_name
            }
            
            if evaluation_result:
                evaluation_result.metadata.update(metadata)
            
            return TestResult(
                test_case_id=test_case.id,
                test_case_name=test_case.name,
                status=status,
                evaluation_result=evaluation_result,
                error_message=error_message,
                execution_time=execution_time,
                metadata=metadata
            )
            
        except Exception as e:
            end_time = time.time()
            execution_time = end_time - start_time
            
            return TestResult(
                test_case_id=test_case.id,
                test_case_name=test_case.name,
                status=TestStatus.ERROR,
                error_message=str(e),
                execution_time=execution_time,
                metadata={
                    "error_type": type(e).__name__,
                    "model": self.model_name
                }
            )
    
    def _check_expected_metrics(
        self,
        evaluation_result: Optional[EvaluationResult],
        expected_metrics: Dict[str, float]
    ) -> TestStatus:
        """Check if evaluation results meet expected metrics."""
        if not evaluation_result:
            return TestStatus.FAILED
        
        for metric, expected_value in expected_metrics.items():
            actual_value = evaluation_result.scores.get(metric, 0)
            if actual_value < expected_value:
                return TestStatus.FAILED
        
        return TestStatus.PASSED

