"""
Model comparator for comparing different models or configurations.
"""

from typing import List, Dict, Any, Callable, Optional
from datetime import datetime

from ..models import BatchTestResult, TestSuite
from ..test_runner import BatchRunner
from ..evaluators import LLMJudgeEvaluator, MetricCalculator, SafetyChecker


class ModelComparator:
    """
    Compares different models or agent configurations.
    
    Features:
    - Run same test suite with different models
    - Compare performance metrics
    - Identify best model for use case
    - Cost-performance analysis
    """
    
    def __init__(self):
        """Initialize the Model Comparator."""
        pass
    
    def compare_models(
        self,
        test_suite: TestSuite,
        agent_functions: Dict[str, Callable[[str], str]],
        model_names: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Compare multiple models/configurations on the same test suite.
        
        Args:
            test_suite: Test suite to run
            agent_functions: Dictionary mapping model/config names to agent functions
            model_names: Optional mapping of config names to actual model names
            
        Returns:
            Comparison results with metrics for each model
        """
        results = {}
        
        for config_name, agent_function in agent_functions.items():
            model_name = (model_names or {}).get(config_name, "gpt-4")
            
            # Create evaluators for this model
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
            
            batch_result = runner.run_suite(test_suite)
            results[config_name] = {
                "model_name": model_name,
                "batch_result": batch_result,
                "metrics": {
                    "pass_rate": (batch_result.passed / batch_result.total_tests * 100) if batch_result.total_tests > 0 else 0,
                    "average_scores": batch_result.average_scores,
                    "total_cost": self._calculate_total_cost(batch_result),
                    "avg_latency": self._calculate_avg_latency(batch_result),
                    "total_tests": batch_result.total_tests
                }
            }
        
        # Determine winner
        winner = self._determine_winner(results)
        
        return {
            "test_suite_id": test_suite.id,
            "test_suite_name": test_suite.name,
            "results": results,
            "winner": winner,
            "comparison_date": datetime.now()
        }
    
    def _calculate_total_cost(self, batch_result: BatchTestResult) -> float:
        """Calculate total cost from batch result."""
        total_cost = 0.0
        for result in batch_result.test_results:
            if result.metadata and "metrics" in result.metadata:
                metrics = result.metadata["metrics"]
                if "total_cost" in metrics:
                    total_cost += metrics["total_cost"]
        return total_cost
    
    def _calculate_avg_latency(self, batch_result: BatchTestResult) -> float:
        """Calculate average latency from batch result."""
        latencies = []
        for result in batch_result.test_results:
            if result.metadata and "metrics" in result.metadata:
                metrics = result.metadata["metrics"]
                if "latency" in metrics:
                    latencies.append(metrics["latency"])
        
        if not latencies:
            return 0.0
        
        return sum(latencies) / len(latencies)
    
    def _determine_winner(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Determine the best performing model."""
        if not results:
            return {}
        
        # Score each model (higher is better)
        scores = {}
        for config_name, result_data in results.items():
            metrics = result_data["metrics"]
            
            # Weighted score: pass_rate (40%), avg_score (40%), cost efficiency (20%)
            pass_rate = metrics["pass_rate"]
            avg_score = sum(metrics["average_scores"].values()) / len(metrics["average_scores"]) if metrics["average_scores"] else 0
            
            # Cost efficiency (inverse of cost, normalized)
            total_cost = metrics["total_cost"]
            cost_efficiency = 1.0 / (total_cost + 0.01)  # Avoid division by zero
            
            # Normalize scores (0-100)
            weighted_score = (pass_rate * 0.4) + (avg_score * 10 * 0.4) + (cost_efficiency * 1000 * 0.2)
            scores[config_name] = weighted_score
        
        # Find winner
        winner_name = max(scores, key=scores.get)
        
        return {
            "config_name": winner_name,
            "score": scores[winner_name],
            "all_scores": scores
        }

