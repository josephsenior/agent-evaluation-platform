"""
Baseline manager for establishing and managing performance baselines.
"""

from typing import Optional, Dict, Any
from datetime import datetime

from ..models import Baseline, BatchTestResult
from ..storage.test_results_db import TestResultsDB


class BaselineManager:
    """
    Manages performance baselines for test suites.
    
    Features:
    - Create baselines from test results
    - Update baselines
    - Retrieve baselines
    - Compare against baselines
    """
    
    def __init__(self, results_db: Optional[TestResultsDB] = None):
        """
        Initialize the Baseline Manager.
        
        Args:
            results_db: Test results database
        """
        self.results_db = results_db or TestResultsDB()
    
    def create_baseline(
        self,
        batch_result: BatchTestResult,
        name: str,
        description: Optional[str] = None,
        model_name: Optional[str] = None,
        agent_config: Optional[Dict[str, Any]] = None
    ) -> Baseline:
        """
        Create a baseline from test results.
        
        Args:
            batch_result: Test results to use as baseline
            name: Name for the baseline
            description: Optional description
            model_name: Model name used
            agent_config: Agent configuration used
            
        Returns:
            Created Baseline object
        """
        # Calculate pass rate
        pass_rate = (batch_result.passed / batch_result.total_tests * 100) if batch_result.total_tests > 0 else 0
        
        # Combine average scores with pass rate
        metrics = batch_result.average_scores.copy()
        metrics["pass_rate"] = pass_rate
        metrics["total_tests"] = batch_result.total_tests
        metrics["execution_time"] = batch_result.total_execution_time
        
        baseline = Baseline(
            id=f"{batch_result.suite_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            name=name,
            description=description,
            test_suite_id=batch_result.suite_id,
            metrics=metrics,
            model_name=model_name,
            agent_config=agent_config or {}
        )
        
        # Save baseline
        self.results_db.save_baseline(baseline)
        
        return baseline
    
    def get_baseline(self, baseline_id: str) -> Optional[Baseline]:
        """
        Get a baseline by ID.
        
        Args:
            baseline_id: Baseline ID
            
        Returns:
            Baseline object or None
        """
        return self.results_db.load_baseline(baseline_id)
    
    def get_latest_baseline(self, suite_id: str) -> Optional[Baseline]:
        """
        Get the latest baseline for a test suite.
        
        Args:
            suite_id: Test suite ID
            
        Returns:
            Latest Baseline or None
        """
        baselines = self.results_db.list_baselines()
        
        # Filter baselines for this suite
        suite_baselines = [b for b in baselines if b.startswith(suite_id)]
        
        if not suite_baselines:
            return None
        
        # Get the latest one (by ID timestamp)
        latest_id = max(suite_baselines)
        return self.results_db.load_baseline(latest_id)
    
    def list_baselines(self, suite_id: Optional[str] = None) -> list[Baseline]:
        """
        List all baselines, optionally filtered by suite.
        
        Args:
            suite_id: Optional suite ID to filter by
            
        Returns:
            List of Baseline objects
        """
        baseline_ids = self.results_db.list_baselines()
        
        baselines = []
        for baseline_id in baseline_ids:
            baseline = self.results_db.load_baseline(baseline_id)
            if baseline:
                if suite_id is None or baseline.test_suite_id == suite_id:
                    baselines.append(baseline)
        
        return baselines

