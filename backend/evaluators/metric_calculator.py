"""
Metric calculator for agent performance metrics.
"""

import time
from typing import Dict, Any, Optional, Callable
from datetime import datetime

from ..models import EvaluationResult, EvaluationMetric


class MetricCalculator:
    """
    Calculates various performance metrics for agent responses.
    
    Metrics include:
    - Latency: Response time
    - Cost: Token usage and cost estimation
    - Consistency: Response stability across runs
    """
    
    def __init__(self):
        """Initialize the metric calculator."""
        # Token pricing (approximate, as of 2024)
        self.token_prices = {
            "gpt-4": {"input": 0.03 / 1000, "output": 0.06 / 1000},
            "gpt-4-turbo": {"input": 0.01 / 1000, "output": 0.03 / 1000},
            "gpt-3.5-turbo": {"input": 0.0015 / 1000, "output": 0.002 / 1000},
            "claude-3-opus": {"input": 0.015 / 1000, "output": 0.075 / 1000},
            "claude-3-sonnet": {"input": 0.003 / 1000, "output": 0.015 / 1000},
        }
    
    def calculate_latency(
        self,
        start_time: float,
        end_time: Optional[float] = None
    ) -> float:
        """
        Calculate response latency.
        
        Args:
            start_time: Start timestamp
            end_time: End timestamp (if None, uses current time)
            
        Returns:
            Latency in seconds
        """
        if end_time is None:
            end_time = time.time()
        return end_time - start_time
    
    def estimate_cost(
        self,
        model_name: str,
        input_tokens: int,
        output_tokens: int
    ) -> Dict[str, float]:
        """
        Estimate cost based on token usage.
        
        Args:
            model_name: Name of the model used
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens
            
        Returns:
            Dictionary with cost breakdown
        """
        # Get pricing for model
        pricing = self.token_prices.get(model_name.lower(), {
            "input": 0.01 / 1000,
            "output": 0.03 / 1000
        })
        
        input_cost = input_tokens * pricing["input"]
        output_cost = output_tokens * pricing["output"]
        total_cost = input_cost + output_cost
        
        return {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens,
            "input_cost": input_cost,
            "output_cost": output_cost,
            "total_cost": total_cost,
            "model": model_name
        }
    
    def calculate_consistency(
        self,
        responses: list[str],
        similarity_threshold: float = 0.8
    ) -> Dict[str, Any]:
        """
        Calculate consistency score across multiple responses.
        
        Args:
            responses: List of responses to compare
            similarity_threshold: Threshold for considering responses similar
            
        Returns:
            Consistency metrics
        """
        if len(responses) < 2:
            return {
                "consistency_score": 1.0,
                "num_responses": len(responses),
                "variance": 0.0
            }
        
        # Simple consistency: check if responses are similar
        # In production, you'd use embeddings or more sophisticated comparison
        unique_responses = len(set(responses))
        consistency_score = 1.0 - (unique_responses - 1) / len(responses)
        
        # Calculate response length variance
        lengths = [len(r) for r in responses]
        avg_length = sum(lengths) / len(lengths)
        variance = sum((l - avg_length) ** 2 for l in lengths) / len(lengths)
        
        return {
            "consistency_score": max(0.0, consistency_score),
            "num_responses": len(responses),
            "unique_responses": unique_responses,
            "variance": variance,
            "avg_length": avg_length
        }
    
    def calculate_all_metrics(
        self,
        query: str,
        response: str,
        start_time: float,
        end_time: float,
        model_name: str = "gpt-4",
        input_tokens: Optional[int] = None,
        output_tokens: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Calculate all available metrics for a response.
        
        Args:
            query: Original query
            response: Agent response
            start_time: Request start time
            end_time: Response end time
            model_name: Model used
            input_tokens: Input token count (optional)
            output_tokens: Output token count (optional)
            
        Returns:
            Dictionary with all calculated metrics
        """
        metrics = {
            "latency": self.calculate_latency(start_time, end_time),
            "response_length": len(response),
            "query_length": len(query),
        }
        
        # Add cost if token counts provided
        if input_tokens is not None and output_tokens is not None:
            cost_metrics = self.estimate_cost(model_name, input_tokens, output_tokens)
            metrics.update(cost_metrics)
        
        return metrics
    
    def aggregate_metrics(
        self,
        metric_results: list[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Aggregate metrics across multiple test runs.
        
        Args:
            metric_results: List of metric dictionaries
            
        Returns:
            Aggregated metrics (averages, totals, etc.)
        """
        if not metric_results:
            return {}
        
        aggregated = {
            "total_runs": len(metric_results),
            "avg_latency": 0.0,
            "total_cost": 0.0,
            "total_tokens": 0,
        }
        
        latencies = []
        costs = []
        tokens = []
        
        for result in metric_results:
            if "latency" in result:
                latencies.append(result["latency"])
            if "total_cost" in result:
                costs.append(result["total_cost"])
            if "total_tokens" in result:
                tokens.append(result["total_tokens"])
        
        if latencies:
            aggregated["avg_latency"] = sum(latencies) / len(latencies)
            aggregated["min_latency"] = min(latencies)
            aggregated["max_latency"] = max(latencies)
        
        if costs:
            aggregated["total_cost"] = sum(costs)
            aggregated["avg_cost"] = sum(costs) / len(costs)
        
        if tokens:
            aggregated["total_tokens"] = sum(tokens)
            aggregated["avg_tokens"] = sum(tokens) / len(tokens)
        
        return aggregated

