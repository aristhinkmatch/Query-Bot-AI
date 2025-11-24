"""
LLM Router - Task 14
Palm Plantation Intelligence System

This module provides intelligent LLM routing based on query complexity,
cost optimization, and performance requirements.
"""

import asyncio
import time
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple, Union
from dataclasses import dataclass, asdict
from enum import Enum
import json


class LLMProvider(Enum):
    """LLM provider types."""
    GPT_OSS_20B = "gpt_oss_20b"
    QWEN3_32B = "qwen3_32b"
    QWEN3_235B = "qwen3_235b"
    NEMOTRON = "nemotron"
    LLAMA4 = "llama4"
    GEMINI_FLASH = "gemini_flash"


class QueryType(Enum):
    """Query type classifications."""
    FAST_OPERATIONAL = "fast_operational"
    COMPLEX_ANALYSIS = "complex_analysis"
    MULTIMODAL = "multimodal"
    HIGH_CONTEXT = "high_context"
    GENERAL = "general"
    EMERGENCY = "emergency"


class BudgetMode(Enum):
    """Budget optimization modes."""
    COST_MINIMIZED = "cost_minimized"
    BALANCED = "balanced"
    PERFORMANCE = "performance"


@dataclass
class QueryFeatures:
    """Extracted query features."""
    token_count: int
    complexity_score: float
    has_images: bool
    has_documents: bool
    urgency: int  # 0-1
    user_tier: int  # 1-5
    domain: str
    language: str
    expected_output_length: int

    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class LLMCharacteristics:
    """LLM characteristics."""
    provider: LLMProvider
    cost_per_1k_tokens: float
    fixed_cost: float
    avg_latency: float
    accuracy_score: float
    context_window: int
    supports_thinking: bool
    supports_vision: bool
    multilingual: bool

    def to_dict(self) -> Dict:
        result = asdict(self)
        result['provider'] = self.provider.value
        return result


@dataclass
class LLMChoice:
    """LLM selection result."""
    primary: LLMProvider
    fallback: Optional[LLMProvider]
    reasoning: str
    estimated_cost: float
    estimated_latency: float
    confidence: float
    alternatives: List[LLMProvider]
    metadata: Dict[str, Any]

    def to_dict(self) -> Dict:
        result = asdict(self)
        result['primary'] = self.primary.value
        result['fallback'] = self.fallback.value if self.fallback else None
        result['alternatives'] = [llm.value for llm in self.alternatives]
        return result


@dataclass
class RoutingDecision:
    """Complete routing decision."""
    query_id: str
    features: QueryFeatures
    choice: LLMChoice
    routing_rules_applied: List[str]
    cost_benefit_analysis: Dict[str, Any]
    performance_prediction: Dict[str, Any]
    timestamp: datetime

    def to_dict(self) -> Dict:
        result = asdict(self)
        result['timestamp'] = self.timestamp.isoformat()
        return result


class LLMRouter:
    """
    Intelligent LLM Router.

    Features:
    - Query classification and feature extraction
    - Cost-performance optimization
    - Dynamic routing rules
    - Fallback system
    - A/B testing support
    """

    def __init__(self):
        """Initialize LLM router."""
        self.llm_registry = self._initialize_llm_registry()
        self.routing_history = []
        self.performance_cache = {}
        self.ab_test_config = None

        # Statistics
        self.stats = {
            "total_routed": 0,
            "llm_distribution": {},
            "avg_cost": 0.0,
            "avg_latency": 0.0,
            "success_rate": 0.98,
            "fallback_used": 0
        }

    def _initialize_llm_registry(self) -> Dict[LLMProvider, LLMCharacteristics]:
        """Initialize LLM characteristics registry."""
        return {
            LLMProvider.GPT_OSS_20B: LLMCharacteristics(
                provider=LLMProvider.GPT_OSS_20B,
                cost_per_1k_tokens=0.0001,
                fixed_cost=0.0,
                avg_latency=1.2,
                accuracy_score=0.82,
                context_window=32768,
                supports_thinking=False,
                supports_vision=False,
                multilingual=True
            ),
            LLMProvider.QWEN3_32B: LLMCharacteristics(
                provider=LLMProvider.QWEN3_32B,
                cost_per_1k_tokens=0.0002,
                fixed_cost=0.0,
                avg_latency=1.8,
                accuracy_score=0.88,
                context_window=131072,
                supports_thinking=False,
                supports_vision=False,
                multilingual=True
            ),
            LLMProvider.QWEN3_235B: LLMCharacteristics(
                provider=LLMProvider.QWEN3_235B,
                cost_per_1k_tokens=0.001,
                fixed_cost=0.0,
                avg_latency=4.5,
                accuracy_score=0.94,
                context_window=131072,
                supports_thinking=True,
                supports_vision=False,
                multilingual=True
            ),
            LLMProvider.NEMOTRON: LLMCharacteristics(
                provider=LLMProvider.NEMOTRON,
                cost_per_1k_tokens=0.0005,
                fixed_cost=0.01,
                avg_latency=2.8,
                accuracy_score=0.90,
                context_window=128000,
                supports_thinking=False,
                supports_vision=True,
                multilingual=True
            ),
            LLMProvider.LLAMA4: LLMCharacteristics(
                provider=LLMProvider.LLAMA4,
                cost_per_1k_tokens=0.002,
                fixed_cost=0.02,
                avg_latency=8.5,
                accuracy_score=0.96,
                context_window=1048576,
                supports_thinking=True,
                supports_vision=True,
                multilingual=True
            ),
            LLMProvider.GEMINI_FLASH: LLMCharacteristics(
                provider=LLMProvider.GEMINI_FLASH,
                cost_per_1k_tokens=0.0001,
                fixed_cost=0.005,
                avg_latency=1.0,
                accuracy_score=0.85,
                context_window=1000000,
                supports_thinking=False,
                supports_vision=True,
                multilingual=True
            )
        }

    async def route_query(
        self,
        query: str,
        context: Optional[Dict[str, Any]] = None
    ) -> RoutingDecision:
        """
        Route query to optimal LLM.

        Args:
            query: Query text
            context: Optional query context

        Returns:
            RoutingDecision with selected LLM
        """
        start_time = time.time()

        try:
            context = context or {}
            query_id = self._generate_query_id(query)

            # Step 1: Extract features
            features = await self._extract_features(query, context)

            # Step 2: Get candidate LLMs
            candidates = await self._get_candidate_llms(features, context)

            # Step 3: Calculate routing scores
            scored_candidates = await self._score_candidates(
                candidates, features, context
            )

            # Step 4: Select optimal LLM
            choice = await self._select_optimal_llm(
                scored_candidates, features, context
            )

            # Step 5: Determine fallback
            fallback = await self._determine_fallback(choice, features)

            # Step 6: Create routing decision
            routing_decision = RoutingDecision(
                query_id=query_id,
                features=features,
                choice=LLMChoice(
                    primary=choice,
                    fallback=fallback,
                    reasoning=await self._generate_reasoning(choice, features, context),
                    estimated_cost=await self._estimate_cost(choice, features),
                    estimated_latency=await self._estimate_latency(choice, features),
                    confidence=await self._calculate_confidence(choice, features),
                    alternatives=[c[0] for c in scored_candidates[1:3]],
                    metadata={
                        "routing_strategy": context.get("budget_mode", "balanced"),
                        "priority": context.get("priority", "normal")
                    }
                ),
                routing_rules_applied=await self._get_applied_rules(features, context),
                cost_benefit_analysis=await self._analyze_cost_benefit(choice, features),
                performance_prediction=await self._predict_performance(choice, features),
                timestamp=datetime.now()
            )

            # Update statistics
            self._update_statistics(routing_decision)

            return routing_decision

        except Exception as e:
            # Return default routing on error
            return RoutingDecision(
                query_id=self._generate_query_id(query),
                features=await self._extract_features(query, {}),
                choice=LLMChoice(
                    primary=LLMProvider.GPT_OSS_20B,
                    fallback=None,
                    reasoning=f"Fallback due to error: {str(e)}",
                    estimated_cost=0.001,
                    estimated_latency=1.5,
                    confidence=0.5,
                    alternatives=[],
                    metadata={}
                ),
                routing_rules_applied=["error_fallback"],
                cost_benefit_analysis={},
                performance_prediction={},
                timestamp=datetime.now()
            )

    async def _extract_features(
        self,
        query: str,
        context: Dict[str, Any]
    ) -> QueryFeatures:
        """Extract features from query."""
        # Count tokens (simplified)
        token_count = len(query.split()) * 1.3  # Approximate token count

        # Calculate complexity score
        complexity_indicators = [
            len(query.split()),  # Length
            query.count("?") > 0,  # Question
            "vs" in query.lower() or "compare" in query.lower(),  # Comparison
            "forecast" in query.lower() or "predict" in query.lower(),  # Forecasting
            "analyze" in query.lower(),  # Analysis
            "strategy" in query.lower(),  # Strategy
            "report" in query.lower(),  # Report
            "quarter" in query.lower() or "annual" in query.lower()  # Time-sensitive
        ]
        complexity_score = sum(complexity_indicators) / len(complexity_indicators)

        # Detect multimodal content
        has_images = context.get("has_images", False) or any(
            ext in query.lower() for ext in [".jpg", ".png", ".jpeg", "image", "picture"]
        )
        has_documents = context.get("has_documents", False) or any(
            ext in query.lower() for ext in [".pdf", ".doc", ".docx", "document"]
        )

        # Extract other features
        urgency = context.get("urgency", 0.5)
        user_tier = context.get("user_tier", 3)
        domain = context.get("domain", "general")
        language = context.get("language", "en")
        expected_output_length = context.get("expected_output_length", 500)

        return QueryFeatures(
            token_count=token_count,
            complexity_score=complexity_score,
            has_images=has_images,
            has_documents=has_documents,
            urgency=urgency,
            user_tier=user_tier,
            domain=domain,
            language=language,
            expected_output_length=expected_output_length
        )

    async def _get_candidate_llms(
        self,
        features: QueryFeatures,
        context: Dict[str, Any]
    ) -> List[LLMProvider]:
        """Get candidate LLMs based on features."""
        candidates = []

        # High-context queries
        if features.token_count > 10000 or features.domain == "executive":
            candidates.append(LLMProvider.LLAMA4)

        # Multimodal queries
        if features.has_images or features.has_documents:
            candidates.extend([LLMProvider.NEMOTRON, LLMProvider.GEMINI_FLASH])

        # Complex analysis
        if features.complexity_score > 0.6:
            candidates.extend([LLMProvider.QWEN3_235B, LLMProvider.QWEN3_32B])

        # Fast operational queries
        if features.complexity_score < 0.3 or features.urgency > 0.8:
            candidates.append(LLMProvider.GPT_OSS_20B)

        # Default fallback
        if not candidates:
            candidates = [LLMProvider.QWEN3_32B, LLMProvider.GPT_OSS_20B]

        return list(set(candidates))

    async def _score_candidates(
        self,
        candidates: List[LLMProvider],
        features: QueryFeatures,
        context: Dict[str, Any]
    ) -> List[Tuple[LLMProvider, float]]:
        """Score candidate LLMs."""
        scored = []

        budget_mode = BudgetMode(context.get("budget_mode", "balanced"))
        max_latency = context.get("max_latency", 3.0)
        min_accuracy = context.get("min_accuracy", 0.85)

        for llm in candidates:
            llm_char = self.llm_registry[llm]

            # Calculate cost
            estimated_tokens = features.token_count + features.expected_output_length
            cost = (estimated_tokens / 1000) * llm_char.cost_per_1k_tokens + llm_char.fixed_cost

            # Calculate performance score
            latency_score = max(0, 1 - (llm_char.avg_latency / max_latency))
            accuracy_score = llm_char.accuracy_score

            # Combined score based on budget mode
            if budget_mode == BudgetMode.COST_MINIMIZED:
                score = (1 - cost / 0.01) * 0.6 + latency_score * 0.2 + accuracy_score * 0.2
            elif budget_mode == BudgetMode.PERFORMANCE:
                score = accuracy_score * 0.7 + latency_score * 0.2 + (1 - cost / 0.01) * 0.1
            else:  # BALANCED
                score = accuracy_score * 0.5 + latency_score * 0.3 + (1 - cost / 0.01) * 0.2

            # Apply feature-specific adjustments
            if features.urgency > 0.8 and llm_char.avg_latency > 3.0:
                score *= 0.7  # Penalize slow LLMs for urgent queries

            if features.complexity_score > 0.7 and llm_char.accuracy_score < 0.9:
                score *= 0.8  # Penalize low accuracy for complex queries

            scored.append((llm, score))

        # Sort by score (descending)
        return sorted(scored, key=lambda x: x[1], reverse=True)

    async def _select_optimal_llm(
        self,
        scored_candidates: List[Tuple[LLMProvider, float]],
        features: QueryFeatures,
        context: Dict[str, Any]
    ) -> LLMProvider:
        """Select optimal LLM from scored candidates."""
        if not scored_candidates:
            return LLMProvider.GPT_OSS_20B

        # A/B testing support
        if self.ab_test_config:
            variant = self._get_ab_test_variant(features)
            if variant == "b" and len(scored_candidates) > 1:
                # Use second choice for variant B
                return scored_candidates[1][0]

        # Select best candidate
        return scored_candidates[0][0]

    async def _determine_fallback(
        self,
        primary: LLMProvider,
        features: QueryFeatures
    ) -> Optional[LLMProvider]:
        """Determine fallback LLM."""
        # Fallback hierarchy based on primary
        fallback_map = {
            LLMProvider.QWEN3_235B: LLMProvider.QWEN3_32B,
            LLMProvider.LLAMA4: LLMProvider.QWEN3_235B,
            LLMProvider.NEMOTRON: LLMProvider.QWEN3_32B,
            LLMProvider.QWEN3_32B: LLMProvider.GPT_OSS_20B,
            LLMProvider.GPT_OSS_20B: None,
            LLMProvider.GEMINI_FLASH: LLMProvider.GPT_OSS_20B
        }

        return fallback_map.get(primary)

    async def _generate_reasoning(
        self,
        llm: LLMProvider,
        features: QueryFeatures,
        context: Dict[str, Any]
    ) -> str:
        """Generate human-readable reasoning."""
        llm_char = self.llm_registry[llm]
        reasons = []

        if features.complexity_score > 0.6:
            reasons.append(f"complex query (score: {features.complexity_score:.2f})")
        elif features.complexity_score < 0.3:
            reasons.append(f"simple query (score: {features.complexity_score:.2f})")

        if features.urgency > 0.8:
            reasons.append(f"high urgency ({features.urgency:.2f})")

        if features.has_images or features.has_documents:
            reasons.append("multimodal input detected")

        if features.token_count > 10000:
            reasons.append(f"large context ({features.token_count:.0f} tokens)")

        # LLM-specific reasons
        if llm == LLMProvider.GPT_OSS_20B:
            reasons.append("fast response prioritized")
        elif llm == LLMProvider.QWEN3_235B:
            reasons.append("thinking mode for complex analysis")
        elif llm == LLMProvider.LLAMA4:
            reasons.append("high-context analysis required")

        return "; ".join(reasons) if reasons else "default selection"

    async def _estimate_cost(
        self,
        llm: LLMProvider,
        features: QueryFeatures
    ) -> float:
        """Estimate query cost."""
        llm_char = self.llm_registry[llm]
        estimated_tokens = features.token_count + features.expected_output_length
        return (estimated_tokens / 1000) * llm_char.cost_per_1k_tokens + llm_char.fixed_cost

    async def _estimate_latency(
        self,
        llm: LLMProvider,
        features: QueryFeatures
    ) -> float:
        """Estimated query latency."""
        llm_char = self.llm_registry[llm]
        base_latency = llm_char.avg_latency

        # Adjust for query complexity
        complexity_factor = 1 + (features.complexity_score * 0.5)
        # Adjust for output length
        output_factor = 1 + (features.expected_output_length / 1000)

        return base_latency * complexity_factor * output_factor

    async def _calculate_confidence(
        self,
        llm: LLMProvider,
        features: QueryFeatures
    ) -> float:
        """Calculate routing confidence."""
        llm_char = self.llm_registry[llm]

        # Base confidence from LLM accuracy
        confidence = llm_char.accuracy_score

        # Adjust for feature match
        if features.complexity_score > 0.6 and llm_char.accuracy_score > 0.9:
            confidence += 0.05
        if features.urgency > 0.8 and llm_char.avg_latency < 2.0:
            confidence += 0.05

        return min(1.0, confidence)

    def _generate_query_id(self, query: str) -> str:
        """Generate unique query ID."""
        return hashlib.md5(f"{query}_{time.time()}".encode()).hexdigest()[:12]

    async def _get_applied_rules(
        self,
        features: QueryFeatures,
        context: Dict[str, Any]
    ) -> List[str]:
        """Get list of applied routing rules."""
        rules = []

        if features.token_count > 10000:
            rules.append("high_context_rule")

        if features.complexity_score > 0.6:
            rules.append("complexity_threshold_rule")

        if features.urgency > 0.8:
            rules.append("speed_priority_rule")

        if features.has_images:
            rules.append("multimodal_vision_rule")

        budget_mode = context.get("budget_mode", "balanced")
        rules.append(f"budget_mode_{budget_mode}")

        return rules

    async def _analyze_cost_benefit(
        self,
        llm: LLMProvider,
        features: QueryFeatures
    ) -> Dict[str, Any]:
        """Analyze cost-benefit of selection."""
        estimated_cost = await self._estimate_cost(llm, features)
        estimated_latency = await self._estimate_latency(llm, features)

        # Calculate savings vs premium LLM
        premium_cost = await self._estimate_cost(LLMProvider.QWEN3_235B, features)
        savings = premium_cost - estimated_cost

        return {
            "estimated_cost": round(estimated_cost, 6),
            "estimated_latency": round(estimated_latency, 2),
            "vs_premium_llm": {
                "premium_cost": round(premium_cost, 6),
                "savings": round(savings, 6),
                "savings_percentage": round((savings / premium_cost * 100) if premium_cost > 0 else 0, 2)
            },
            "cost_per_second": round(estimated_cost / estimated_latency, 6)
        }

    async def _predict_performance(
        self,
        llm: LLMProvider,
        features: QueryFeatures
    ) -> Dict[str, Any]:
        """Predict query performance."""
        llm_char = self.llm_registry[llm]

        return {
            "expected_accuracy": llm_char.accuracy_score,
            "expected_latency": llm_char.avg_latency,
            "success_probability": 0.98,
            "resource_usage": {
                "context_window": f"{features.token_count}/{llm_char.context_window}",
                "within_limits": features.token_count < llm_char.context_window
            }
        }

    def _get_ab_test_variant(self, features: QueryFeatures) -> str:
        """Get A/B test variant (simplified)."""
        # Simplified A/B testing based on query hash
        query_hash = hash(f"{features.token_count}_{features.complexity_score}")
        return "b" if query_hash % 2 == 0 else "a"

    def _update_statistics(self, decision: RoutingDecision) -> None:
        """Update routing statistics."""
        self.stats["total_routed"] += 1

        # Update LLM distribution
        llm_str = decision.choice.primary.value
        self.stats["llm_distribution"][llm_str] = \
            self.stats["llm_distribution"].get(llm_str, 0) + 1

        # Update averages
        total = self.stats["total_routed"]
        current_avg_cost = self.stats["avg_cost"]
        current_avg_latency = self.stats["avg_latency"]

        self.stats["avg_cost"] = (
            (current_avg_cost * (total - 1) + decision.choice.estimated_cost) / total
        )
        self.stats["avg_latency"] = (
            (current_avg_latency * (total - 1) + decision.choice.estimated_latency) / total
        )

        if decision.choice.fallback:
            self.stats["fallback_used"] += 1

    async def batch_route(
        self,
        queries: List[Dict[str, Any]]
    ) -> List[RoutingDecision]:
        """
        Route multiple queries in batch.

        Args:
            queries: List of query dictionaries

        Returns:
            List of RoutingDecision
        """
        tasks = [
            self.route_query(q["text"], q.get("context"))
            for q in queries
        ]

        return await asyncio.gather(*tasks)

    def get_routing_statistics(self) -> Dict[str, Any]:
        """Get routing statistics."""
        return {
            "status": "success",
            "statistics": {
                "total_routed": self.stats["total_routed"],
                "avg_cost": round(self.stats["avg_cost"], 6),
                "avg_latency": round(self.stats["avg_latency"], 2),
                "success_rate": self.stats["success_rate"],
                "fallback_usage_rate": round(
                    self.stats["fallback_used"] / max(1, self.stats["total_routed"]), 3
                )
            },
            "llm_distribution": self.stats["llm_distribution"],
            "registered_llms": {
                llm.value: char.to_dict()
                for llm, char in self.llm_registry.items()
            },
            "capabilities": {
                "query_types": [t.value for t in QueryType],
                "budget_modes": [m.value for m in BudgetMode],
                "routing_features": [
                    "cost_optimization",
                    "performance_balancing",
                    "fallback_support",
                    "ab_testing",
                    "real_time_adaptation"
                ]
            }
        }

    def set_ab_test_config(self, config: Dict[str, Any]) -> None:
        """Set A/B testing configuration."""
        self.ab_test_config = config

    def clear_statistics(self) -> None:
        """Clear routing statistics."""
        self.stats = {
            "total_routed": 0,
            "llm_distribution": {},
            "avg_cost": 0.0,
            "avg_latency": 0.0,
            "success_rate": 0.98,
            "fallback_used": 0
        }
