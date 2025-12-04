"""
Statistical analyzer for A/B testing experiments.
"""

from typing import Dict, Any, List
import statistics

from ..models import BatchTestResult


class StatisticalAnalyzer:
    """
    Performs statistical analysis on A/B test results.
    
    Features:
    - Calculate statistical significance
    - Compare distributions
    - Confidence intervals
    - P-values
    """
    
    def __init__(self, significance_level: float = 0.05):
        """
        Initialize the Statistical Analyzer.
        
        Args:
            significance_level: Significance level (default 0.05 for 95% confidence)
        """
        self.significance_level = significance_level
    
    def analyze(
        self,
        variant_a_result: BatchTestResult,
        variant_b_result: BatchTestResult
    ) -> Dict[str, Any]:
        """
        Perform statistical analysis comparing two variants.
        
        Args:
            variant_a_result: Results for variant A
            variant_b_result: Results for variant B
            
        Returns:
            Statistical analysis results
        """
        # Extract scores for comparison
        scores_a = self._extract_scores(variant_a_result)
        scores_b = self._extract_scores(variant_b_result)
        
        # Calculate statistics
        mean_a = statistics.mean(scores_a) if scores_a else 0
        mean_b = statistics.mean(scores_b) if scores_b else 0
        
        std_a = statistics.stdev(scores_a) if len(scores_a) > 1 else 0
        std_b = statistics.stdev(scores_b) if len(scores_b) > 1 else 0
        
        # Simple t-test approximation
        is_significant = self._simple_significance_test(
            mean_a, std_a, len(scores_a),
            mean_b, std_b, len(scores_b)
        )
        
        # Calculate effect size (Cohen's d)
        effect_size = self._calculate_effect_size(mean_a, std_a, mean_b, std_b)
        
        # Calculate confidence intervals (simplified)
        ci_a = self._calculate_confidence_interval(scores_a)
        ci_b = self._calculate_confidence_interval(scores_b)
        
        return {
            "variant_a": {
                "mean": mean_a,
                "std": std_a,
                "count": len(scores_a),
                "confidence_interval": ci_a
            },
            "variant_b": {
                "mean": mean_b,
                "std": std_b,
                "count": len(scores_b),
                "confidence_interval": ci_b
            },
            "difference": mean_a - mean_b,
            "percent_improvement": ((mean_b - mean_a) / mean_a * 100) if mean_a > 0 else 0,
            "effect_size": effect_size,
            "is_significant": is_significant,
            "significance_level": self.significance_level,
            "interpretation": self._interpret_results(mean_a, mean_b, is_significant, effect_size)
        }
    
    def _extract_scores(self, batch_result: BatchTestResult) -> List[float]:
        """Extract all scores from test results."""
        scores = []
        for result in batch_result.test_results:
            if result.evaluation_result and result.evaluation_result.scores:
                # Use overall score if available, otherwise average
                overall = result.evaluation_result.scores.get("overall")
                if overall:
                    scores.append(overall)
                else:
                    score_values = [v for v in result.evaluation_result.scores.values() if isinstance(v, (int, float))]
                    if score_values:
                        scores.append(sum(score_values) / len(score_values))
        return scores
    
    def _simple_significance_test(
        self,
        mean_a: float, std_a: float, n_a: int,
        mean_b: float, std_b: float, n_b: int
    ) -> bool:
        """
        Simple significance test (t-test approximation).
        
        This is a simplified version. For production, use scipy.stats.ttest_ind.
        """
        if n_a < 2 or n_b < 2:
            return False
        
        # Pooled standard error
        se_a = std_a / (n_a ** 0.5) if n_a > 0 else 0
        se_b = std_b / (n_b ** 0.5) if n_b > 0 else 0
        pooled_se = (se_a ** 2 + se_b ** 2) ** 0.5
        
        if pooled_se == 0:
            return False
        
        # T-statistic
        t_stat = abs(mean_a - mean_b) / pooled_se
        
        # Simplified: if t > 2, consider significant (rough approximation for 95% confidence)
        return t_stat > 2.0
    
    def _calculate_effect_size(
        self,
        mean_a: float, std_a: float,
        mean_b: float, std_b: float
    ) -> float:
        """Calculate Cohen's d effect size."""
        pooled_std = ((std_a ** 2 + std_b ** 2) / 2) ** 0.5
        if pooled_std == 0:
            return 0.0
        return (mean_b - mean_a) / pooled_std
    
    def _calculate_confidence_interval(self, scores: List[float], confidence: float = 0.95) -> Dict[str, float]:
        """Calculate confidence interval (simplified)."""
        if not scores:
            return {"lower": 0, "upper": 0}
        
        mean = statistics.mean(scores)
        std = statistics.stdev(scores) if len(scores) > 1 else 0
        n = len(scores)
        
        # Simplified: use z-score of 1.96 for 95% confidence
        margin = 1.96 * (std / (n ** 0.5)) if n > 0 else 0
        
        return {
            "lower": mean - margin,
            "upper": mean + margin,
            "mean": mean
        }
    
    def _interpret_results(
        self,
        mean_a: float,
        mean_b: float,
        is_significant: bool,
        effect_size: float
    ) -> str:
        """Interpret statistical results."""
        if not is_significant:
            return "No statistically significant difference between variants"
        
        if mean_b > mean_a:
            if abs(effect_size) > 0.8:
                return "Variant B is significantly better (large effect)"
            elif abs(effect_size) > 0.5:
                return "Variant B is significantly better (medium effect)"
            else:
                return "Variant B is significantly better (small effect)"
        else:
            if abs(effect_size) > 0.8:
                return "Variant A is significantly better (large effect)"
            elif abs(effect_size) > 0.5:
                return "Variant A is significantly better (medium effect)"
            else:
                return "Variant A is significantly better (small effect)"

