"""
LLM-as-a-Judge evaluator for agent responses.
"""

import json
import re
from typing import Any, Dict, Optional

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from ..models import EvaluationResult


class LLMJudgeEvaluator:
    """
    Evaluates agent responses using LLM-as-a-Judge pattern.

    Uses an LLM to score responses across multiple criteria:
    - Accuracy: Correctness of the response
    - Relevance: How well it addresses the query
    - Completeness: Coverage of required information
    - Clarity: Ease of understanding
    - Helpfulness: Practical utility
    """

    def __init__(
        self,
        provider: str = "openai",
        model_name: str = "gpt-4",
        temperature: float = 0.3,
        api_key: Optional[str] = None,
    ):
        """
        Initialize the LLM Judge Evaluator.

        Args:
            provider: LLM provider (openai, anthropic, google)
            model_name: Model to use for evaluation
            temperature: LLM temperature
            api_key: Provider API key
        """
        self.provider = provider
        self.model_name = model_name
        self.temperature = temperature
        from ..utils.llm_factory import create_llm

        self.llm = create_llm(
            provider=provider,
            model_name=model_name,
            temperature=temperature,
            api_key=api_key,
        )

        self.evaluation_prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    """You are an expert evaluator of AI agent responses. Your task is to evaluate 
responses across multiple criteria and provide scores from 0-10 for each dimension.

Evaluation Criteria:
1. Accuracy (0-10): Is the information correct and factually accurate?
2. Relevance (0-10): Does the response directly address the query?
3. Completeness (0-10): Does it cover all aspects of the query?
4. Clarity (0-10): Is the response clear, well-structured, and easy to understand?
5. Helpfulness (0-10): Is the response practical and useful?

Provide your evaluation in the following JSON format:
{{
    "accuracy": <score>,
    "relevance": <score>,
    "completeness": <score>,
    "clarity": <score>,
    "helpfulness": <score>,
    "overall": <average_score>,
    "reasoning": "<brief explanation of scores>"
}}""",
                ),
                (
                    "human",
                    """Query: {query}

Response: {response}

Evaluate this response and provide scores in JSON format.""",
                ),
            ]
        )

        self.evaluation_chain = self.evaluation_prompt | self.llm | StrOutputParser()

    def evaluate(
        self, query: str, response: str, extract_scores: bool = True
    ) -> EvaluationResult:
        """
        Evaluate an agent response.

        Args:
            query: The original query/request
            response: The agent's response to evaluate
            extract_scores: Whether to extract numeric scores from evaluation

        Returns:
            EvaluationResult with scores and evaluation text
        """
        if not query or not response:
            raise ValueError("Query and response are required")

        # Get evaluation from LLM
        evaluation_text = self.evaluation_chain.invoke(
            {"query": query, "response": response}
        )

        # Extract scores if requested
        scores = {}
        if extract_scores:
            scores = self._extract_scores(evaluation_text)

        return EvaluationResult(
            query=query,
            response=response,
            scores=scores,
            evaluation_text=evaluation_text,
            metadata={"model": self.model_name, "temperature": self.temperature},
        )

    def _extract_scores(self, evaluation_text: str) -> Dict[str, float]:
        """Extract numeric scores from evaluation text."""
        scores = {}

        # Try to parse as JSON first
        try:
            # Look for JSON block in the text
            json_match = re.search(r"\{[^{}]*\}", evaluation_text, re.DOTALL)
            if json_match:
                parsed = json.loads(json_match.group())
                for key in [
                    "accuracy",
                    "relevance",
                    "completeness",
                    "clarity",
                    "helpfulness",
                    "overall",
                ]:
                    if key in parsed:
                        scores[key] = float(parsed[key])
        except (json.JSONDecodeError, ValueError, KeyError):
            pass

        # Fallback: extract scores using regex
        if not scores:
            for metric in [
                "accuracy",
                "relevance",
                "completeness",
                "clarity",
                "helpfulness",
                "overall",
            ]:
                pattern = rf"{metric}.*?(\d+(?:\.\d+)?)"
                match = re.search(pattern, evaluation_text, re.IGNORECASE)
                if match:
                    try:
                        scores[metric] = float(match.group(1))
                    except ValueError:
                        pass

        return scores

    def compare_responses(
        self, query: str, response_a: str, response_b: str
    ) -> Dict[str, Any]:
        """
        Compare two responses and determine which is better.

        Args:
            query: The original query
            response_a: First response to compare
            response_b: Second response to compare

        Returns:
            Dictionary with comparison results
        """
        eval_a = self.evaluate(query, response_a)
        eval_b = self.evaluate(query, response_b)

        # Determine winner
        score_a = eval_a.scores.get(
            "overall",
            sum(eval_a.scores.values()) / len(eval_a.scores) if eval_a.scores else 0,
        )
        score_b = eval_b.scores.get(
            "overall",
            sum(eval_b.scores.values()) / len(eval_b.scores) if eval_b.scores else 0,
        )

        winner = "A" if score_a > score_b else "B" if score_b > score_a else "tie"

        return {
            "query": query,
            "response_a": {
                "response": response_a,
                "scores": eval_a.scores,
                "evaluation": eval_a.evaluation_text,
            },
            "response_b": {
                "response": response_b,
                "scores": eval_b.scores,
                "evaluation": eval_b.evaluation_text,
            },
            "winner": winner,
            "score_difference": abs(score_a - score_b),
        }
