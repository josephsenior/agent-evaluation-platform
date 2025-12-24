"""
Performance tracker for monitoring metrics over time.
"""

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from ..models import BatchTestResult, PerformanceMetrics
from ..storage.metrics_storage import MetricsStorage
from ..storage.test_results_db import TestResultsDB


class PerformanceTracker:
    """
    Tracks performance metrics over time.
    
    Features:
    - Record performance metrics
    - Track trends
    - Detect performance degradation
    - Generate performance reports
    """
    
    def __init__(
        self,
        metrics_storage: Optional[MetricsStorage] = None,
        results_db: Optional[TestResultsDB] = None
    ):
        """
        Initialize the Performance Tracker.
        
        Args:
            metrics_storage: Metrics storage
            results_db: Test results database
        """
        self.metrics_storage = metrics_storage or MetricsStorage()
        self.results_db = results_db or TestResultsDB()
    
    def record_metrics(
        self,
        batch_result: BatchTestResult,
        model_name: Optional[str] = None,
        agent_config: Optional[Dict[str, Any]] = None
    ) -> PerformanceMetrics:
        """
        Record performance metrics from a test run.
        
        Args:
            batch_result: Batch test result
            model_name: Model name used
            agent_config: Agent configuration used
            
        Returns:
            Recorded PerformanceMetrics object
        """
        # Calculate pass rate
        pass_rate = (batch_result.passed / batch_result.total_tests * 100) if batch_result.total_tests > 0 else 0
        
        # Combine metrics
        metrics = batch_result.average_scores.copy()
        metrics["pass_rate"] = pass_rate
        metrics["total_tests"] = batch_result.total_tests
        metrics["execution_time"] = batch_result.total_execution_time
        
        # Calculate cost and latency if available
        total_cost = 0.0
        avg_latency = 0.0
        latencies = []
        
        for result in batch_result.test_results:
            if result.metadata and "metrics" in result.metadata:
                result_metrics = result.metadata["metrics"]
                if "total_cost" in result_metrics:
                    total_cost += result_metrics["total_cost"]
                if "latency" in result_metrics:
                    latencies.append(result_metrics["latency"])
        
        if latencies:
            avg_latency = sum(latencies) / len(latencies)
        
        metrics["total_cost"] = total_cost
        metrics["avg_latency"] = avg_latency
        
        performance_metrics = PerformanceMetrics(
            timestamp=batch_result.timestamp,
            test_suite_id=batch_result.suite_id,
            metrics=metrics,
            model_name=model_name,
            agent_config=agent_config or {}
        )
        
        # Save metrics
        self.metrics_storage.save_metrics(performance_metrics)
        
        return performance_metrics
    
    def get_trends(
        self,
        test_suite_id: str,
        metric_name: str,
        days: int = 30
    ) -> List[Dict[str, Any]]:
        """
        Get trend data for a specific metric.
        
        Args:
            test_suite_id: Test suite ID
            metric_name: Name of the metric to track
            days: Number of days to look back
            
        Returns:
            List of timestamp-value pairs
        """
        start_date = datetime.now() - timedelta(days=days)
        metrics_history = self.metrics_storage.get_metrics_history(
            test_suite_id=test_suite_id,
            start_date=start_date
        )
        
        trends = []
        for metrics in metrics_history:
            if metric_name in metrics.metrics:
                trends.append({
                    "timestamp": metrics.timestamp,
                    "value": metrics.metrics[metric_name]
                })
        
        return trends
    
    def detect_degradation(
        self,
        test_suite_id: str,
        metric_name: str,
        threshold_percent: float = 10.0,
        days: int = 7
    ) -> Optional[Dict[str, Any]]:
        """
        Detect performance degradation for a metric.
        
        Args:
            test_suite_id: Test suite ID
            metric_name: Metric to check
            threshold_percent: Percentage drop to consider degradation
            days: Days to look back for baseline
            
        Returns:
            Degradation report or None if no degradation
        """
        trends = self.get_trends(test_suite_id, metric_name, days=days)
        
        if len(trends) < 2:
            return None
        
        # Get baseline (average of first half)
        baseline_values = [t["value"] for t in trends[:len(trends)//2]]
        baseline_avg = sum(baseline_values) / len(baseline_values) if baseline_values else 0
        
        # Get recent values (last few)
        recent_values = [t["value"] for t in trends[-3:]]
        recent_avg = sum(recent_values) / len(recent_values) if recent_values else 0
        
        if baseline_avg == 0:
            return None
        
        change_percent = ((recent_avg - baseline_avg) / baseline_avg) * 100
        
        if change_percent < -threshold_percent:
            return {
                "metric": metric_name,
                "baseline_avg": baseline_avg,
                "recent_avg": recent_avg,
                "change_percent": change_percent,
                "degradation": True,
                "severity": "high" if abs(change_percent) > 20 else "medium"
            }
        
        return None

