"""
Voice Query Router - Task 13
Palm Plantation Intelligence System

This module routes voice queries to optimal LLMs based on complexity,
language, and query type for multilingual voice processing.
"""

import asyncio
import time
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from enum import Enum


class QueryComplexity(Enum):
    """Query complexity levels."""
    SIMPLE = "simple"
    MODERATE = "moderate"
    COMPLEX = "complex"
    ANALYTICAL = "analytical"


class QueryLanguage(Enum):
    """Query language types."""
    INDONESIAN = "id"
    ENGLISH = "en"
    MIXED = "mixed"
    UNKNOWN = "unknown"


class LLMProvider(Enum):
    """LLM provider types."""
    GPT_OSS_20B = "gpt_oss_20b"
    QWEN3_235B = "qwen3_235b"
    LLAMA4_MAVERICK = "llama4_maverick"
    GEMINI_FLASH = "gemini_flash"


@dataclass
class VoiceQuery:
    """Voice query representation."""
    query_id: str
    original_text: str
    enhanced_text: str
    language: QueryLanguage
    complexity: QueryComplexity
    domain: str
    confidence: float
    keywords: List[str]
    intent: str
    metadata: Dict[str, Any]

    def to_dict(self) -> Dict:
        result = asdict(self)
        result['language'] = self.language.value
        result['complexity'] = self.complexity.value
        return result


@dataclass
class RoutingDecision:
    """LLM routing decision."""
    query_id: str
    selected_llm: LLMProvider
    confidence: float
    reasoning: str
    fallback_llm: Optional[LLMProvider]
    estimated_response_time: float
    estimated_cost: float
    routing_rules_applied: List[str]

    def to_dict(self) -> Dict:
        result = asdict(self)
        result['selected_llm'] = self.selected_llm.value
        result['fallback_llm'] = self.fallback_llm.value if self.fallback_llm else None
        return result


@dataclass
class RoutingStatistics:
    """Routing statistics."""
    total_queries: int
    llm_distribution: Dict[str, int]
    avg_response_time: float
    avg_cost: float
    success_rate: float
    complexity_distribution: Dict[str, int]
    language_distribution: Dict[str, int]

    def to_dict(self) -> Dict:
        result = asdict(self)
        return result


class VoiceQueryRouter:
    """
    Router for voice queries to optimal LLMs.

    Routes based on:
    - Query complexity
    - Language (Indonesian/English/mixed)
    - Domain type (production, budget, yield, etc.)
    - Query length and structure
    - Real-time requirements
    """

    def __init__(self):
        """Initialize voice query router."""
        self.routing_history = []
        self.statistics = RoutingStatistics(
            total_queries=0,
            llm_distribution={llm.value: 0 for llm in LLMProvider},
            avg_response_time=0.0,
            avg_cost=0.0,
            success_rate=0.95,
            complexity_distribution={comp.value: 0 for comp in QueryComplexity},
            language_distribution={lang.value: 0 for lang in QueryLanguage}
        )

        # Routing rules configuration
        self.routing_rules = {
            # GPT-OSS-20B for simple, fast queries
            LLMProvider.GPT_OSS_20B: {
                "complexity": [QueryComplexity.SIMPLE],
                "max_tokens": 100,
                "max_response_time": 2.0,  # seconds
                "max_cost": 0.001,
                "languages": [QueryLanguage.INDONESIAN, QueryLanguage.ENGLISH],
                "domains": ["production_check", "basic_metrics", "status_updates"]
            },
            # Qwen3-235B for moderate complexity with multilingual support
            LLMProvider.QWEN3_235B: {
                "complexity": [QueryComplexity.MODERATE, QueryComplexity.COMPLEX],
                "max_tokens": 500,
                "max_response_time": 5.0,
                "max_cost": 0.01,
                "languages": [QueryLanguage.MIXED, QueryLanguage.INDONESIAN, QueryLanguage.ENGLISH],
                "domains": ["budget_analysis", "yield_analysis", "comparative_metrics", "trends"]
            },
            # Llama 4 Maverick for complex analytical queries
            LLMProvider.LLAMA4_MAVERICK: {
                "complexity": [QueryComplexity.ANALYTICAL, QueryComplexity.COMPLEX],
                "max_tokens": 2000,
                "max_response_time": 15.0,
                "max_cost": 0.05,
                "languages": [QueryLanguage.INDONESIAN, QueryLanguage.ENGLISH],
                "domains": ["strategic_analysis", "forecasting", "cross_domain_analysis"]
            },
            # Gemini Flash for real-time simple queries
            LLMProvider.GEMINI_FLASH: {
                "complexity": [QueryComplexity.SIMPLE],
                "max_tokens": 200,
                "max_response_time": 1.5,
                "max_cost": 0.0005,
                "languages": [QueryLanguage.MIXED],
                "domains": ["quick_facts", "simple_calculations", "status_checks"]
            }
        }

    async def route_query(self, voice_query: VoiceQuery) -> RoutingDecision:
        """
        Route voice query to optimal LLM.

        Args:
            voice_query: Parsed voice query

        Returns:
            RoutingDecision with selected LLM
        """
        start_time = time.time()

        try:
            # Evaluate routing criteria
            criteria_scores = await self._evaluate_routing_criteria(voice_query)

            # Select best LLM based on scores
            selected_llm = await self._select_optimal_llm(voice_query, criteria_scores)

            # Determine fallback
            fallback_llm = await self._determine_fallback(selected_llm, voice_query)

            # Calculate metrics
            estimated_response_time = self._estimate_response_time(selected_llm, voice_query)
            estimated_cost = self._estimate_cost(selected_llm, voice_query)

            # Apply routing rules
            routing_rules_applied = self._get_applied_rules(selected_llm, voice_query)

            # Create decision
            decision = RoutingDecision(
                query_id=voice_query.query_id,
                selected_llm=selected_llm,
                confidence=criteria_scores.get(selected_llm, 0.0),
                reasoning=await self._generate_routing_reasoning(selected_llm, voice_query),
                fallback_llm=fallback_llm,
                estimated_response_time=estimated_response_time,
                estimated_cost=estimated_cost,
                routing_rules_applied=routing_rules_applied
            )

            # Update statistics
            self._update_statistics(voice_query, decision, time.time() - start_time)

            # Store in history
            self.routing_history.append({
                "timestamp": datetime.now(),
                "query_id": voice_query.query_id,
                "selected_llm": selected_llm.value,
                "confidence": decision.confidence,
                "response_time": estimated_response_time
            })

            return decision

        except Exception as e:
            # Fallback to GPT-OSS-20B for errors
            fallback_decision = RoutingDecision(
                query_id=voice_query.query_id,
                selected_llm=LLMProvider.GPT_OSS_20B,
                confidence=0.5,
                reasoning=f"Fallback due to error: {str(e)}",
                fallback_llm=None,
                estimated_response_time=2.0,
                estimated_cost=0.001,
                routing_rules_applied=["error_fallback"]
            )
            return fallback_decision

    async def _evaluate_routing_criteria(
        self,
        voice_query: VoiceQuery
    ) -> Dict[LLMProvider, float]:
        """Evaluate routing criteria for each LLM."""
        scores = {}

        for llm_provider, rules in self.routing_rules.items():
            score = 0.0
            max_score = 0.0

            # Complexity match (weight: 30%)
            max_score += 30
            if voice_query.complexity in rules["complexity"]:
                score += 30

            # Language support (weight: 25%)
            max_score += 25
            if voice_query.language in rules["languages"]:
                score += 25

            # Domain match (weight: 25%)
            max_score += 25
            if voice_query.domain in rules["domains"]:
                score += 25

            # Response time requirement (weight: 10%)
            max_score += 10
            if voice_query.metadata.get("priority") == "real_time":
                if rules["max_response_time"] <= 2.0:
                    score += 10

            # Cost efficiency (weight: 10%)
            max_score += 10
            if voice_query.metadata.get("cost_sensitive", False):
                # Prefer lower cost for cost-sensitive queries
                if rules["max_cost"] <= 0.005:
                    score += 10

            # Normalize score
            scores[llm_provider] = (score / max_score) * 100 if max_score > 0 else 0

        return scores

    async def _select_optimal_llm(
        self,
        voice_query: VoiceQuery,
        criteria_scores: Dict[LLMProvider, float]
    ) -> LLMProvider:
        """Select optimal LLM based on scores and additional factors."""
        # Start with highest scoring LLM
        best_llm = max(criteria_scores.items(), key=lambda x: x[1])[0]

        # Apply additional routing logic
        # Rule 1: Mixed language queries prefer Qwen3-235B
        if voice_query.language == QueryLanguage.MIXED:
            if LLMProvider.QWEN3_235B in criteria_scores:
                return LLMProvider.QWEN3_235B

        # Rule 2: Very short queries use GPT-OSS-20B
        if len(voice_query.enhanced_text.split()) <= 5:
            return LLMProvider.GPT_OSS_20B

        # Rule 3: Real-time priority overrides
        if voice_query.metadata.get("priority") == "real_time":
            if LLMProvider.GEMINI_FLASH in criteria_scores:
                return LLMProvider.GEMINI_FLASH
            elif LLMProvider.GPT_OSS_20B in criteria_scores:
                return LLMProvider.GPT_OSS_20B

        # Rule 4: Complex analytical queries prefer Llama 4
        if voice_query.complexity == QueryComplexity.ANALYTICAL:
            return LLMProvider.LLAMA4_MAVERICK

        # Default: return best scoring LLM
        return best_llm

    async def _determine_fallback(
        self,
        selected_llm: LLMProvider,
        voice_query: VoiceQuery
    ) -> Optional[LLMProvider]:
        """Determine fallback LLM for primary selection."""
        fallback_map = {
            LLMProvider.QWEN3_235B: LLMProvider.GPT_OSS_20B,
            LLMProvider.LLAMA4_MAVERICK: LLMProvider.QWEN3_235B,
            LLMProvider.GPT_OSS_20B: LLMProvider.GEMINI_FLASH,
            LLMProvider.GEMINI_FLASH: LLMProvider.GPT_OSS_20B
        }

        fallback = fallback_map.get(selected_llm)

        # Check if fallback makes sense
        if fallback:
            fallback_rules = self.routing_rules[fallback]
            if voice_query.complexity not in fallback_rules["complexity"]:
                return None

        return fallback

    def _estimate_response_time(
        self,
        llm_provider: LLMProvider,
        voice_query: VoiceQuery
    ) -> float:
        """Estimate response time for LLM."""
        base_time = self.routing_rules[llm_provider]["max_response_time"]

        # Adjust based on query complexity
        complexity_multipliers = {
            QueryComplexity.SIMPLE: 0.5,
            QueryComplexity.MODERATE: 0.8,
            QueryComplexity.COMPLEX: 1.0,
            QueryComplexity.ANALYTICAL: 1.5
        }

        multiplier = complexity_multipliers.get(voice_query.complexity, 1.0)

        # Adjust based on query length
        word_count = len(voice_query.enhanced_text.split())
        length_factor = min(2.0, 1.0 + (word_count / 100))

        return base_time * multiplier * length_factor

    def _estimate_cost(
        self,
        llm_provider: LLMProvider,
        voice_query: VoiceQuery
    ) -> float:
        """Estimate cost for LLM query."""
        base_cost = self.routing_rules[llm_provider]["max_cost"]

        # Adjust based on query length
        word_count = len(voice_query.enhanced_text.split())
        cost_factor = 1.0 + (word_count / 200)

        return base_cost * cost_factor

    def _get_applied_rules(
        self,
        llm_provider: LLMProvider,
        voice_query: VoiceQuery
    ) -> List[str]:
        """Get list of routing rules applied."""
        rules_applied = []
        rules = self.routing_rules[llm_provider]

        if voice_query.complexity in rules["complexity"]:
            rules_applied.append(f"complexity_match_{voice_query.complexity.value}")

        if voice_query.language in rules["languages"]:
            rules_applied.append(f"language_support_{voice_query.language.value}")

        if voice_query.domain in rules["domains"]:
            rules_applied.append(f"domain_match_{voice_query.domain}")

        if voice_query.metadata.get("priority") == "real_time":
            rules_applied.append("real_time_priority")

        if voice_query.metadata.get("cost_sensitive"):
            rules_applied.append("cost_sensitive")

        return rules_applied

    async def _generate_routing_reasoning(
        self,
        llm_provider: LLMProvider,
        voice_query: VoiceQuery
    ) -> str:
        """Generate human-readable routing reasoning."""
        reasons = []

        # Complexity reasoning
        complexity_map = {
            QueryComplexity.SIMPLE: "simple query",
            QueryComplexity.MODERATE: "moderately complex query",
            QueryComplexity.COMPLEX: "complex query",
            QueryComplexity.ANALYTICAL: "analytical query requiring deep analysis"
        }
        reasons.append(f"Query classified as {complexity_map[voice_query.complexity]}")

        # Language reasoning
        lang_map = {
            QueryLanguage.INDONESIAN: "Indonesian language",
            QueryLanguage.ENGLISH: "English language",
            QueryLanguage.MIXED: "mixed language (Indonesian/English)"
        }
        reasons.append(f"Primary language: {lang_map[voice_query.language]}")

        # LLM-specific reasoning
        llm_reasons = {
            LLMProvider.GPT_OSS_20B: "fast response time requirement (<2s)",
            LLMProvider.QWEN3_235B: "multilingual support for mixed queries",
            LLMProvider.LLAMA4_MAVERICK: "analytical depth required",
            LLMProvider.GEMINI_FLASH: "real-time simple query optimization"
        }
        reasons.append(f"Selected {llm_reasons.get(llm_provider, 'best fit')} based on query characteristics")

        return "; ".join(reasons)

    def _update_statistics(
        self,
        voice_query: VoiceQuery,
        decision: RoutingDecision,
        processing_time: float
    ) -> None:
        """Update routing statistics."""
        self.statistics.total_queries += 1
        self.statistics.llm_distribution[decision.selected_llm.value] += 1
        self.statistics.complexity_distribution[voice_query.complexity.value] += 1
        self.statistics.language_distribution[voice_query.language.value] += 1

        # Update average response time
        total = self.statistics.total_queries
        current_avg = self.statistics.avg_response_time
        self.statistics.avg_response_time = (
            (current_avg * (total - 1) + processing_time) / total
        )

        # Update average cost
        current_cost_avg = self.statistics.avg_cost
        self.statistics.avg_cost = (
            (current_cost_avg * (total - 1) + decision.estimated_cost) / total
        )

    async def batch_route_queries(
        self,
        voice_queries: List[VoiceQuery]
    ) -> List[RoutingDecision]:
        """
        Route multiple voice queries in batch.

        Args:
            voice_queries: List of voice queries

        Returns:
            List of routing decisions
        """
        tasks = [self.route_query(query) for query in voice_queries]
        decisions = await asyncio.gather(*tasks, return_exceptions=True)

        # Convert exceptions to error decisions
        final_decisions = []
        for i, decision in enumerate(decisions):
            if isinstance(decision, Exception):
                error_decision = RoutingDecision(
                    query_id=voice_queries[i].query_id,
                    selected_llm=LLMProvider.GPT_OSS_20B,
                    confidence=0.0,
                    reasoning=f"Routing error: {str(decision)}",
                    fallback_llm=None,
                    estimated_response_time=2.0,
                    estimated_cost=0.001,
                    routing_rules_applied=["error_fallback"]
                )
                final_decisions.append(error_decision)
            else:
                final_decisions.append(decision)

        return final_decisions

    def get_routing_statistics(self) -> Dict[str, Any]:
        """Get routing statistics."""
        return {
            "status": "success",
            "statistics": {
                "total_queries": self.statistics.total_queries,
                "avg_response_time": round(self.statistics.avg_response_time, 3),
                "avg_cost": round(self.statistics.avg_cost, 6),
                "success_rate": self.statistics.success_rate
            },
            "llm_distribution": self.statistics.llm_distribution,
            "complexity_distribution": self.statistics.complexity_distribution,
            "language_distribution": self.statistics.language_distribution,
            "routing_rules": {
                llm.value: {
                    "complexity_levels": [c.value for c in rules["complexity"]],
                    "supported_languages": [l.value for l in rules["languages"]],
                    "max_response_time": rules["max_response_time"],
                    "max_cost": rules["max_cost"]
                }
                for llm, rules in self.routing_rules.items()
            },
            "recent_routes": self.routing_history[-20:] if self.routing_history else []
        }

    def get_capabilities(self) -> Dict[str, Any]:
        """Get router capabilities."""
        return {
            "status": "success",
            "capabilities": {
                "supported_llms": [llm.value for llm in LLMProvider],
                "supported_languages": [lang.value for lang in QueryLanguage],
                "supported_complexity": [comp.value for comp in QueryComplexity],
                "routing_features": [
                    "automatic_llm_selection",
                    "complexity_based_routing",
                    "language_aware_routing",
                    "cost_optimization",
                    "response_time_optimization",
                    "fallback_support"
                ],
                "performance_targets": {
                    "gpt_oss_20b": {"response_time": "<2s", "cost": "<$0.001"},
                    "qwen3_235b": {"response_time": "<5s", "cost": "<$0.01"},
                    "llama4_maverick": {"response_time": "<15s", "cost": "<$0.05"},
                    "gemini_flash": {"response_time": "<1.5s", "cost": "<$0.0005"}
                }
            },
            "configuration": self.routing_rules
        }

    def clear_history(self) -> None:
        """Clear routing history."""
        self.routing_history.clear()
        self.statistics = RoutingStatistics(
            total_queries=0,
            llm_distribution={llm.value: 0 for llm in LLMProvider},
            avg_response_time=0.0,
            avg_cost=0.0,
            success_rate=0.95,
            complexity_distribution={comp.value: 0 for comp in QueryComplexity},
            language_distribution={lang.value: 0 for lang in QueryLanguage}
        )

    def optimize_routing_rules(self, performance_data: Dict[str, Any]) -> None:
        """
        Optimize routing rules based on performance data.

        Args:
            performance_data: Historical performance data
        """
        # Extract insights from performance data
        # In production, this would use ML to optimize routing

        # Example optimizations based on performance data
        if performance_data.get("high_success_rate_llm") == "qwen3_235b":
            # Increase confidence for Qwen3-235B for mixed language
            self.routing_rules[LLMProvider.QWEN3_235B]["complexity"].append(
                QueryComplexity.MODERATE
            )

        if performance_data.get("fastest_llm") == "gemini_flash":
            # Promote Gemini Flash for simple queries
            self.routing_rules[LLMProvider.GEMINI_FLASH]["domains"].append(
                "quick_responses"
            )

        # Update statistics
        self.statistics.total_queries = 0  # Reset for new optimization cycle
