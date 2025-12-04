"""
Batch runner for executing multiple test cases.
"""

from typing import List, Dict, Any, Optional, Callable
from datetime import datetime

from ..models import TestSuite, BatchTestResult, TestResult, TestStatus
from .test_executor import TestExecutor
from ..evaluators import LLMJudgeEvaluator, MetricCalculator, SafetyChecker


class BatchRunner:
    """
    Executes batches of test cases.
    
    Features:
    - Run entire test suites
    - Aggregate results
    - Calculate average scores
    - Generate summary reports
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
        Initialize the Batch Runner.
        
        Args:
            agent_function: Function that takes a query and returns a response
            llm_judge: LLM judge evaluator
            metric_calculator: Metric calculator
            safety_checker: Safety checker
            model_name: Model name for evaluators
        """
        self.executor = TestExecutor(
            agent_function=agent_function,
            llm_judge=llm_judge,
            metric_calculator=metric_calculator,
            safety_checker=safety_checker,
            model_name=model_name
        )
    
    def run_suite(
        self,
        test_suite: TestSuite,
        evaluate: bool = True,
        check_safety: bool = True,
        calculate_metrics: bool = True,
        parallel: bool = False
    ) -> BatchTestResult:
        """
        Run an entire test suite.
        
        Args:
            test_suite: The test suite to run
            evaluate: Whether to run LLM evaluation
            check_safety: Whether to run safety checks
            calculate_metrics: Whether to calculate performance metrics
            parallel: Whether to run tests in parallel (not yet implemented)
            
        Returns:
            BatchTestResult with aggregated results
        """
        import time
        start_time = time.time()
        
        # Execute all test cases
        test_results = []
        for test_case in test_suite.test_cases:
            result = self.executor.execute(
                test_case=test_case,
                evaluate=evaluate,
                check_safety=check_safety,
                calculate_metrics=calculate_metrics
            )
            test_results.append(result)
        
        # Calculate statistics
        total_tests = len(test_results)
        passed = sum(1 for r in test_results if r.status == TestStatus.PASSED)
        failed = sum(1 for r in test_results if r.status == TestStatus.FAILED)
        errors = sum(1 for r in test_results if r.status == TestStatus.ERROR)
        skipped = sum(1 for r in test_results if r.status == TestStatus.SKIPPED)
        
        # Calculate average scores
        average_scores = self._calculate_average_scores(test_results)
        
        # Calculate total execution time
        total_execution_time = time.time() - start_time
        
        return BatchTestResult(
            suite_id=test_suite.id,
            suite_name=test_suite.name,
            total_tests=total_tests,
            passed=passed,
            failed=failed,
            errors=errors,
            skipped=skipped,
            test_results=test_results,
            average_scores=average_scores,
            total_execution_time=total_execution_time,
            metadata={
                "evaluate": evaluate,
                "check_safety": check_safety,
                "calculate_metrics": calculate_metrics
            }
        )
    
    def _calculate_average_scores(
        self,
        test_results: List[TestResult]
    ) -> Dict[str, float]:
        """Calculate average scores across all test results."""
        scores_by_metric = {}
        count_by_metric = {}
        
        for result in test_results:
            if result.evaluation_result and result.evaluation_result.scores:
                for metric, score in result.evaluation_result.scores.items():
                    if metric not in scores_by_metric:
                        scores_by_metric[metric] = 0.0
                        count_by_metric[metric] = 0
                    scores_by_metric[metric] += score
                    count_by_metric[metric] += 1
        
        # Calculate averages
        average_scores = {}
        for metric in scores_by_metric:
            if count_by_metric[metric] > 0:
                average_scores[metric] = scores_by_metric[metric] / count_by_metric[metric]
        
        return average_scores
    
    def run_test_cases(
        self,
        test_cases: List,
        suite_id: str = "custom",
        suite_name: str = "Custom Test Suite",
        **kwargs
    ) -> BatchTestResult:
        """
        Run a list of test cases.
        
        Args:
            test_cases: List of TestCase objects
            suite_id: Suite identifier
            suite_name: Suite name
            **kwargs: Additional arguments passed to run_suite
            
        Returns:
            BatchTestResult with aggregated results
        """
        from ..models import TestSuite
        
        test_suite = TestSuite(
            id=suite_id,
            name=suite_name,
            test_cases=test_cases
        )
        
        return self.run_suite(test_suite, **kwargs)

