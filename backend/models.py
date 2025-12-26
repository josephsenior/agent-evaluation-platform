"""
Data models for the Agent Evaluation & Testing Platform.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class EvaluationMetric(str, Enum):
    """Supported evaluation metrics."""

    ACCURACY = "accuracy"
    RELEVANCE = "relevance"
    COMPLETENESS = "completeness"
    CLARITY = "clarity"
    HELPFULNESS = "helpfulness"
    SAFETY = "safety"
    LATENCY = "latency"
    COST = "cost"
    CONSISTENCY = "consistency"


class TestStatus(str, Enum):
    """Test execution status."""

    PENDING = "pending"
    RUNNING = "running"
    PASSED = "passed"
    FAILED = "failed"
    ERROR = "error"
    SKIPPED = "skipped"


class EvaluationResult(BaseModel):
    """Result of a single evaluation."""

    query: str
    response: str
    scores: Dict[str, float] = Field(default_factory=dict)
    evaluation_text: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.now)


class TestCase(BaseModel):
    """A single test case."""

    id: str
    name: str
    description: Optional[str] = None
    query: str
    expected_output: Optional[str] = None
    expected_metrics: Optional[Dict[str, float]] = None
    context: Optional[Dict[str, Any]] = Field(default_factory=dict)
    tags: List[str] = Field(default_factory=list)
    enabled: bool = True


class TestResult(BaseModel):
    """Result of a test case execution."""

    test_case_id: str
    test_case_name: str
    status: TestStatus
    evaluation_result: Optional[EvaluationResult] = None
    error_message: Optional[str] = None
    execution_time: float = 0.0
    timestamp: datetime = Field(default_factory=datetime.now)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class TestSuite(BaseModel):
    """A collection of test cases."""

    id: str
    name: str
    description: Optional[str] = None
    test_cases: List[TestCase] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class BatchTestResult(BaseModel):
    """Result of a batch test execution."""

    suite_id: str
    suite_name: str
    total_tests: int
    passed: int = 0
    failed: int = 0
    errors: int = 0
    skipped: int = 0
    test_results: List[TestResult] = Field(default_factory=list)
    average_scores: Dict[str, float] = Field(default_factory=dict)
    total_execution_time: float = 0.0
    timestamp: datetime = Field(default_factory=datetime.now)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class Baseline(BaseModel):
    """Baseline performance metrics."""

    id: str
    name: str
    description: Optional[str] = None
    test_suite_id: str
    metrics: Dict[str, float] = Field(default_factory=dict)
    model_name: Optional[str] = None
    agent_config: Optional[Dict[str, Any]] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.now)


class Experiment(BaseModel):
    """A/B testing experiment."""

    id: str
    name: str
    description: Optional[str] = None
    test_suite_id: str
    variant_a: Dict[str, Any] = Field(default_factory=dict)
    variant_b: Dict[str, Any] = Field(default_factory=dict)
    variant_a_results: Optional[BatchTestResult] = None
    variant_b_results: Optional[BatchTestResult] = None
    statistical_significance: Optional[Dict[str, Any]] = None
    winner: Optional[str] = None
    status: str = "pending"
    created_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None


class PerformanceMetrics(BaseModel):
    """Performance metrics over time."""

    timestamp: datetime
    test_suite_id: str
    metrics: Dict[str, float] = Field(default_factory=dict)
    model_name: Optional[str] = None
    agent_config: Optional[Dict[str, Any]] = Field(default_factory=dict)
