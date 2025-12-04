"""
Storage for performance metrics over time.
"""

import json
from typing import List, Dict, Any, Optional
from datetime import datetime
from pathlib import Path

from ..models import PerformanceMetrics


class MetricsStorage:
    """
    Storage for tracking performance metrics over time.
    """
    
    def __init__(self, storage_path: str = "data/metrics"):
        """
        Initialize metrics storage.
        
        Args:
            storage_path: Path to store metrics
        """
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
    
    def save_metrics(self, metrics: PerformanceMetrics) -> str:
        """
        Save performance metrics.
        
        Args:
            metrics: Performance metrics to save
            
        Returns:
            File path where metrics were saved
        """
        timestamp = metrics.timestamp.strftime("%Y%m%d_%H%M%S")
        filename = f"{metrics.test_suite_id}_{timestamp}.json"
        filepath = self.storage_path / filename
        
        data = metrics.model_dump(mode="json")
        
        with open(filepath, "w") as f:
            json.dump(data, f, indent=2, default=str)
        
        return str(filepath)
    
    def get_metrics_history(
        self,
        test_suite_id: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[PerformanceMetrics]:
        """
        Get metrics history for a test suite.
        
        Args:
            test_suite_id: Test suite ID
            start_date: Start date filter (optional)
            end_date: End date filter (optional)
            
        Returns:
            List of PerformanceMetrics objects
        """
        matching_files = list(self.storage_path.glob(f"{test_suite_id}_*.json"))
        
        metrics_list = []
        for filepath in matching_files:
            try:
                with open(filepath, "r") as f:
                    data = json.load(f)
                
                metrics = PerformanceMetrics(**data)
                
                # Apply date filters
                if start_date and metrics.timestamp < start_date:
                    continue
                if end_date and metrics.timestamp > end_date:
                    continue
                
                metrics_list.append(metrics)
            except Exception:
                continue
        
        # Sort by timestamp
        metrics_list.sort(key=lambda m: m.timestamp)
        return metrics_list

