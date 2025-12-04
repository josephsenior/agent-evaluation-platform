"""
Database storage for test results.
"""

import json
import os
from typing import Optional, List, Dict, Any
from datetime import datetime
from pathlib import Path

from ..models import BatchTestResult, TestResult, Baseline


class TestResultsDB:
    """
    Simple file-based database for storing test results.
    
    In production, this would use SQLite, PostgreSQL, or similar.
    """
    
    def __init__(self, db_path: str = "data/test_results"):
        """
        Initialize the test results database.
        
        Args:
            db_path: Path to store test results
        """
        self.db_path = Path(db_path)
        self.db_path.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories
        (self.db_path / "results").mkdir(exist_ok=True)
        (self.db_path / "baselines").mkdir(exist_ok=True)
    
    def save_results(self, batch_result: BatchTestResult) -> str:
        """
        Save batch test results to database.
        
        Args:
            batch_result: Batch test result to save
            
        Returns:
            File path where results were saved
        """
        timestamp = batch_result.timestamp.strftime("%Y%m%d_%H%M%S")
        filename = f"{batch_result.suite_id}_{timestamp}.json"
        filepath = self.db_path / "results" / filename
        
        # Convert to dict for JSON serialization
        data = batch_result.model_dump(mode="json")
        
        with open(filepath, "w") as f:
            json.dump(data, f, indent=2, default=str)
        
        return str(filepath)
    
    def load_results(self, filepath: str) -> BatchTestResult:
        """
        Load batch test results from file.
        
        Args:
            filepath: Path to results file
            
        Returns:
            BatchTestResult object
        """
        with open(filepath, "r") as f:
            data = json.load(f)
        
        return BatchTestResult(**data)
    
    def get_latest_results(self, suite_id: str) -> Optional[BatchTestResult]:
        """
        Get the latest test results for a suite.
        
        Args:
            suite_id: Test suite ID
            
        Returns:
            Latest BatchTestResult or None
        """
        results_dir = self.db_path / "results"
        matching_files = list(results_dir.glob(f"{suite_id}_*.json"))
        
        if not matching_files:
            return None
        
        # Sort by modification time, get latest
        latest_file = max(matching_files, key=lambda p: p.stat().st_mtime)
        return self.load_results(str(latest_file))
    
    def get_all_results(self, suite_id: str) -> List[BatchTestResult]:
        """
        Get all test results for a suite.
        
        Args:
            suite_id: Test suite ID
            
        Returns:
            List of BatchTestResult objects
        """
        results_dir = self.db_path / "results"
        matching_files = list(results_dir.glob(f"{suite_id}_*.json"))
        
        results = []
        for filepath in matching_files:
            try:
                results.append(self.load_results(str(filepath)))
            except Exception:
                continue
        
        # Sort by timestamp
        results.sort(key=lambda r: r.timestamp, reverse=True)
        return results
    
    def save_baseline(self, baseline: Baseline) -> str:
        """
        Save a baseline.
        
        Args:
            baseline: Baseline to save
            
        Returns:
            File path where baseline was saved
        """
        filename = f"{baseline.id}.json"
        filepath = self.db_path / "baselines" / filename
        
        data = baseline.model_dump(mode="json")
        
        with open(filepath, "w") as f:
            json.dump(data, f, indent=2, default=str)
        
        return str(filepath)
    
    def load_baseline(self, baseline_id: str) -> Optional[Baseline]:
        """
        Load a baseline.
        
        Args:
            baseline_id: Baseline ID
            
        Returns:
            Baseline object or None
        """
        filepath = self.db_path / "baselines" / f"{baseline_id}.json"
        
        if not filepath.exists():
            return None
        
        with open(filepath, "r") as f:
            data = json.load(f)
        
        return Baseline(**data)
    
    def list_baselines(self) -> List[str]:
        """
        List all baseline IDs.
        
        Returns:
            List of baseline IDs
        """
        baselines_dir = self.db_path / "baselines"
        return [f.stem for f in baselines_dir.glob("*.json")]

