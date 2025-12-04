"""
Experiment manager for A/B testing agent configurations.
"""

from typing import Dict, Any, Callable, Optional
from datetime import datetime

from ..models import Experiment, TestSuite, BatchTestResult
from ..test_runner import BatchRunner
from ..evaluators import LLMJudgeEvaluator, MetricCalculator, SafetyChecker
from .statistical_analyzer import StatisticalAnalyzer


class ExperimentManager:
    """
    Manages A/B testing experiments for agent configurations.
    
    Features:
    - Create experiments
    - Run A/B tests
    - Statistical analysis
    - Determine winners
    """
    
    def __init__(self):
        """Initialize the Experiment Manager."""
        self.statistical_analyzer = StatisticalAnalyzer()
    
    def create_experiment(
        self,
        name: str,
        test_suite: TestSuite,
        variant_a: Dict[str, Any],
        variant_b: Dict[str, Any],
        description: Optional[str] = None
    ) -> Experiment:
        """
        Create a new A/B testing experiment.
        
        Args:
            name: Experiment name
            test_suite: Test suite to use
            variant_a: Configuration for variant A (must include 'agent_function' and optionally 'model_name')
            variant_b: Configuration for variant B (must include 'agent_function' and optionally 'model_name')
            description: Optional description
            
        Returns:
            Created Experiment object
        """
        experiment = Experiment(
            id=f"exp_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            name=name,
            description=description,
            test_suite_id=test_suite.id,
            variant_a=variant_a,
            variant_b=variant_b,
            status="pending"
        )
        
        return experiment
    
    def run_experiment(
        self,
        experiment: Experiment,
        test_suite: TestSuite
    ) -> Experiment:
        """
        Run an A/B testing experiment.
        
        Args:
            experiment: Experiment to run
            test_suite: Test suite to use
            
        Returns:
            Updated Experiment with results
        """
        # Run variant A
        variant_a_result = self._run_variant(
            test_suite=test_suite,
            variant_config=experiment.variant_a,
            variant_name="A"
        )
        
        # Run variant B
        variant_b_result = self._run_variant(
            test_suite=test_suite,
            variant_config=experiment.variant_b,
            variant_name="B"
        )
        
        # Statistical analysis
        statistical_analysis = self.statistical_analyzer.analyze(
            variant_a_result,
            variant_b_result
        )
        
        # Determine winner
        winner = self._determine_winner(
            variant_a_result,
            variant_b_result,
            statistical_analysis
        )
        
        # Update experiment
        experiment.variant_a_results = variant_a_result
        experiment.variant_b_results = variant_b_result
        experiment.statistical_significance = statistical_analysis
        experiment.winner = winner
        experiment.status = "completed"
        experiment.completed_at = datetime.now()
        
        return experiment
    
    def _run_variant(
        self,
        test_suite: TestSuite,
        variant_config: Dict[str, Any],
        variant_name: str
    ) -> BatchTestResult:
        """Run a single variant of the experiment."""
        agent_function = variant_config.get("agent_function")
        if not agent_function:
            raise ValueError(f"Variant {variant_name} must include 'agent_function'")
        
        model_name = variant_config.get("model_name", "gpt-4")
        
        # Create evaluators
        llm_judge = LLMJudgeEvaluator(model_name=model_name)
        metric_calculator = MetricCalculator()
        safety_checker = SafetyChecker(model_name=model_name)
        
        # Run test suite
        runner = BatchRunner(
            agent_function=agent_function,
            llm_judge=llm_judge,
            metric_calculator=metric_calculator,
            safety_checker=safety_checker,
            model_name=model_name
        )
        
        return runner.run_suite(test_suite)
    
    def _determine_winner(
        self,
        variant_a_result: BatchTestResult,
        variant_b_result: BatchTestResult,
        statistical_analysis: Dict[str, Any]
    ) -> str:
        """Determine the winner of the experiment."""
        # Check if results are statistically significant
        is_significant = statistical_analysis.get("is_significant", False)
        
        if not is_significant:
            return "inconclusive"
        
        # Compare overall scores
        score_a = sum(variant_a_result.average_scores.values()) / len(variant_a_result.average_scores) if variant_a_result.average_scores else 0
        score_b = sum(variant_b_result.average_scores.values()) / len(variant_b_result.average_scores) if variant_b_result.average_scores else 0
        
        # Also consider pass rate
        pass_rate_a = (variant_a_result.passed / variant_a_result.total_tests * 100) if variant_a_result.total_tests > 0 else 0
        pass_rate_b = (variant_b_result.passed / variant_b_result.total_tests * 100) if variant_b_result.total_tests > 0 else 0
        
        # Weighted comparison
        weighted_a = (score_a * 0.6) + (pass_rate_a * 0.4)
        weighted_b = (score_b * 0.6) + (pass_rate_b * 0.4)
        
        if weighted_a > weighted_b:
            return "A"
        elif weighted_b > weighted_a:
            return "B"
        else:
            return "tie"

