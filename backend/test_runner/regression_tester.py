"""
Regression tester for comparing current results with baselines.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime

from ..models import BatchTestResult, Baseline, TestResult, TestStatus
from ..storage.test_results_db import TestResultsDB


class RegressionTester:
    """
    Detects performance regressions by comparing current results with baselines.
    
    Features:
    - Compare against baseline metrics
    - Detect significant performance drops
    - Generate regression reports
    - Flag tests that need attention
    """
    
    def __init__(
        self,
        results_db: Optional[TestResultsDB] = None,
        regression_threshold: float = 0.1
    ):
        """
        Initialize the Regression Tester.
        
        Args:
            results_db: Database for storing/retrieving test results
            regression_threshold: Percentage drop to consider a regression (default 10%)
        """
        self.results_db = results_db
        self.regression_threshold = regression_threshold
    
    def check_regression(
        self,
        current_results: BatchTestResult,
        baseline: Baseline
    ) -> Dict[str, Any]:
        """
        Check if current results show regression compared to baseline.
        
        Args:
            current_results: Current test execution results
            baseline: Baseline to compare against
            
        Returns:
            Dictionary with regression analysis
        """
        regressions = []
        improvements = []
        stable = []
        
        # Compare metrics
        for metric, baseline_value in baseline.metrics.items():
            current_value = current_results.average_scores.get(metric, 0)
            
            if baseline_value == 0:
                continue
            
            change_percent = ((current_value - baseline_value) / baseline_value) * 100
            
            if change_percent < -self.regression_threshold * 100:
                regressions.append({
                    "metric": metric,
                    "baseline": baseline_value,
                    "current": current_value,
                    "change_percent": change_percent,
                    "severity": "high" if abs(change_percent) > 20 else "medium"
                })
            elif change_percent > self.regression_threshold * 100:
                improvements.append({
                    "metric": metric,
                    "baseline": baseline_value,
                    "current": current_value,
                    "change_percent": change_percent
                })
            else:
                stable.append({
                    "metric": metric,
                    "baseline": baseline_value,
                    "current": current_value,
                    "change_percent": change_percent
                })
        
        # Check pass rate
        baseline_pass_rate = baseline.metrics.get("pass_rate", 100.0)
        current_pass_rate = (current_results.passed / current_results.total_tests * 100) if current_results.total_tests > 0 else 0
        
        pass_rate_change = current_pass_rate - baseline_pass_rate
        pass_rate_regression = pass_rate_change < -self.regression_threshold * 100
        
        # Overall regression status
        has_regression = len(regressions) > 0 or pass_rate_regression
        
        return {
            "has_regression": has_regression,
            "regressions": regressions,
            "improvements": improvements,
            "stable_metrics": stable,
            "pass_rate": {
                "baseline": baseline_pass_rate,
                "current": current_pass_rate,
                "change": pass_rate_change,
                "regression": pass_rate_regression
            },
            "summary": {
                "total_regressions": len(regressions),
                "total_improvements": len(improvements),
                "total_stable": len(stable)
            }
        }
    
    def compare_with_latest(
        self,
        current_results: BatchTestResult,
        suite_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Compare current results with the latest stored results.
        
        Args:
            current_results: Current test execution results
            suite_id: Test suite ID to compare against
            
        Returns:
            Regression analysis or None if no previous results
        """
        if not self.results_db:
            return None
        
        # Get latest results for this suite
        latest_results = self.results_db.get_latest_results(suite_id)
        if not latest_results:
            return None
        
        # Create a baseline from latest results
        baseline = Baseline(
            id=f"latest_{suite_id}",
            name="Latest Results",
            test_suite_id=suite_id,
            metrics=latest_results.average_scores
        )
        
        return self.check_regression(current_results, baseline)
    
    def generate_regression_report(
        self,
        regression_analysis: Dict[str, Any]
    ) -> str:
        """
        Generate a human-readable regression report.
        
        Args:
            regression_analysis: Result from check_regression
            
        Returns:
            Formatted report string
        """
        report = []
        report.append("=" * 70)
        report.append("REGRESSION TEST REPORT")
        report.append("=" * 70)
        report.append("")
        
        if regression_analysis["has_regression"]:
            report.append("STATUS: REGRESSION DETECTED")
        else:
            report.append("STATUS: NO REGRESSION")
        
        report.append("")
        
        # Regressions
        if regression_analysis["regressions"]:
            report.append("REGRESSIONS:")
            for reg in regression_analysis["regressions"]:
                report.append(f"  - {reg['metric']}: {reg['baseline']:.2f} -> {reg['current']:.2f} ({reg['change_percent']:.1f}%) [{reg['severity']}]")
            report.append("")
        
        # Improvements
        if regression_analysis["improvements"]:
            report.append("IMPROVEMENTS:")
            for imp in regression_analysis["improvements"]:
                report.append(f"  - {imp['metric']}: {imp['baseline']:.2f} -> {imp['current']:.2f} (+{imp['change_percent']:.1f}%)")
            report.append("")
        
        # Pass rate
        pr = regression_analysis["pass_rate"]
        report.append(f"PASS RATE: {pr['baseline']:.1f}% -> {pr['current']:.1f}% (change: {pr['change']:+.1f}%)")
        if pr["regression"]:
            report.append("  WARNING: Pass rate regression detected!")
        report.append("")
        
        # Summary
        summary = regression_analysis["summary"]
        report.append("SUMMARY:")
        report.append(f"  Regressions: {summary['total_regressions']}")
        report.append(f"  Improvements: {summary['total_improvements']}")
        report.append(f"  Stable: {summary['total_stable']}")
        
        return "\n".join(report)

