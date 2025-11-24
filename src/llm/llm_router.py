"""
LLM Router - Task 8
Palm Plantation Intelligence System

This module provides intelligent routing of queries to optimal LLMs
based on query type, complexity, cost, and performance requirements.
"""

import asyncio
import time
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum

from config.llm_config import (
    LLMProvider,
    QueryComplexity,
    QueryType,
    get_llm_config,
    get_agent_config,
    get_cache_config,
    is_multimodal_query,
    is_high_context_query,
    is_simple_query,
    is_complex_query,
    estimate_query_cost,
    ROUTING_WEIGHTS
)


@dataclass
class QueryClassification:
    """Query classification results."""
    query_type: QueryType
    complexity: QueryComplexity
    domain: str
    requires_thinking: bool
    is_multimodal: bool
    requires_long_context: bool
    context_length: int
    urgency: str  # 'low', 'medium', 'high'
    estimated_tokens: int


@dataclass
class LLMResponse:
    """LLM response structure."""
    llm_provider: LLMProvider
    response: str
    tokens_used: int
    cost: float
    response_time: float
    cached: bool = False
    fallback_used: bool = False


class QueryClassifier:
    """Classifies queries to determine optimal LLM routing."""

    @staticmethod
    def classify_query(query: str, agent_name: str) -> QueryClassification:
        """
        Classify a query based on its content and requirements.

        Args:
            query: The query string to classify
            agent_name: Name of the agent handling the query

        Returns:
            QueryClassification object with classification results
        """
        query_lower = query.lower()

        # Determine query type based on keywords
        query_type = QueryType.GENERAL
        domain = "general"

        if any(keyword in query_lower for keyword in ["tbs", "fresh fruit", "bunch"]):
            query_type = QueryType.TBS_PRODUCTION
            domain = "production"
        elif any(keyword in query_lower for keyword in ["cpo", "crude palm oil"]):
            query_type = QueryType.CPO_YIELD
            domain = "yield"
        elif any(keyword in query_lower for keyword in ["pk", "palm kernel"]):
            query_type = QueryType.PK_YIELD
            domain = "yield"
        elif any(keyword in query_lower for keyword in ["budget", "cost", "expense", "variance"]):
            query_type = QueryType.BUDGET
            domain = "finance"
        elif any(keyword in query_lower for keyword in ["supplier", "supply chain", "sourcing"]):
            query_type = QueryType.SUPPLY_CHAIN
            domain = "supply_chain"
        elif any(keyword in query_lower for keyword in ["forecast", "predict", "projection"]):
            query_type = QueryType.FORECASTING
            domain = "forecasting"
        elif any(keyword in query_lower for keyword in ["weather", "rain", "temperature"]):
            query_type = QueryType.WEATHER
            domain = "weather"
        elif any(keyword in query_lower for keyword in ["hr", "worker", "productivity", "team"]):
            query_type = QueryType.HR
            domain = "hr"

        # Determine complexity
        complexity = QueryComplexity.MODERATE

        if is_simple_query(query):
            complexity = QueryComplexity.SIMPLE
        elif is_complex_query(query):
            complexity = QueryComplexity.COMPLEX
            if len(query) > 500 or "scenario" in query_lower or "what if" in query_lower:
                complexity = QueryComplexity.VERY_COMPLEX

        # Check if requires thinking mode
        requires_thinking = (
            complexity in [QueryComplexity.COMPLEX, QueryComplexity.VERY_COMPLEX] or
            query_type in [QueryType.FORECASTING, QueryType.CPO_YIELD, QueryType.PK_YIELD, QueryType.SUPPLY_CHAIN] or
            any(keyword in query_lower for keyword in ["analyze", "optimize", "trend", "correlation"])
        )

        # Check for multimodal requirements
        is_multimodal_req = is_multimodal_query(query)

        # Check for high-context requirements
        requires_long_context = (
            is_high_context_query(query) or
            len(query) > 5000 or
            "comprehensive" in query_lower or
            "detailed report" in query_lower
        )

        # Estimate tokens
        estimated_tokens = len(query.split()) * 1.3  # Rough estimate

        # Determine urgency
        urgency = "medium"
        if any(keyword in query_lower for keyword in ["urgent", "immediately", "asap"]):
            urgency = "high"
        elif any(keyword in query_lower for keyword in ["when convenient", "no rush"]):
            urgency = "low"

        return QueryClassification(
            query_type=query_type,
            complexity=complexity,
            domain=domain,
            requires_thinking=requires_thinking,
            is_multimodal=is_multimodal_req,
            requires_long_context=requires_long_context,
            context_length=len(query),
            urgency=urgency,
            estimated_tokens=int(estimated_tokens)
        )


class LLMRouter:
    """Routes queries to optimal LLM based on classification."""

    def __init__(self):
        """Initialize the LLM router."""
        self.query_classifier = QueryClassifier()
        self.cache = {}  # Simple in-memory cache

    async def route_query(self,
                         query: str,
                         agent_name: str,
                         budget_mode: str = "balanced") -> Tuple[LLMProvider, QueryClassification]:
        """
        Route a query to the optimal LLM.

        Args:
            query: The query to route
            agent_name: Name of the agent handling the query
            budget_mode: Cost optimization mode ('low', 'balanced', 'performance')

        Returns:
            Tuple of (optimal LLM provider, query classification)
        """
        # Classify the query
        classification = self.query_classifier.classify_query(query, agent_name)

        # Get agent configuration
        agent_config = get_agent_config(agent_name)

        # Determine optimal LLM
        optimal_llm = self._select_optimal_llm(
            classification, agent_config, budget_mode
        )

        return optimal_llm, classification

    def _select_optimal_llm(self,
                           classification: QueryClassification,
                           agent_config: Optional[Dict],
                           budget_mode: str) -> LLMProvider:
        """
        Select the optimal LLM for a classified query.

        Args:
            classification: Query classification results
            agent_config: Agent configuration
            budget_mode: Cost optimization mode

        Returns:
            Optimal LLM provider
        """
        # If no agent config, use defaults
        if not agent_config:
            return self._get_default_llm(classification)

        # Check for special requirements first
        if classification.is_multimodal:
            return LLMProvider.NEMOTRON

        if classification.requires_long_context:
            return LLMProvider.LLAMA4

        # Apply budget mode filter
        if budget_mode == "low":
            # Prefer GPT-OSS-20B for cost savings
            if LLMProvider.GPT_OSS_20B in get_llm_config(LLMProvider.GPT_OSS_20B)["suitable_for"]:
                return LLMProvider.GPT_OSS_20B

        elif budget_mode == "performance":
            # Prefer Qwen3-235B for quality
            if classification.requires_thinking:
                return LLMProvider.QWEN3_235B

        # Default routing based on complexity and domain
        if classification.complexity == QueryComplexity.SIMPLE:
            # Use GPT-OSS-20B for simple queries (fastest, cheapest)
            if classification.domain in ["production", "hr", "weather"]:
                return LLMProvider.GPT_OSS_20B
            else:
                return LLMProvider.QWEN3_32B

        elif classification.complexity == QueryComplexity.COMPLEX:
            # Use Qwen3-235B for complex analysis
            if classification.requires_thinking:
                return LLMProvider.QWEN3_235B
            else:
                return LLMProvider.QWEN3_32B

        elif classification.complexity == QueryComplexity.VERY_COMPLEX:
            # Use Qwen3-235B or Llama4 for very complex
            if classification.requires_long_context:
                return LLMProvider.LLAMA4
            else:
                return LLMProvider.QWEN3_235B

        # Default to agent's primary LLM
        return agent_config.get("primary", LLMProvider.QWEN3_32B)

    def _get_default_llm(self, classification: QueryClassification) -> LLMProvider:
        """Get default LLM when no agent config is available."""
        if classification.is_multimodal:
            return LLMProvider.NEMOTRON
        elif classification.requires_long_context:
            return LLMProvider.LLAMA4
        elif classification.requires_thinking:
            return LLMProvider.QWEN3_235B
        else:
            return LLMProvider.QWEN3_32B

    async def execute_with_llm(self,
                              llm_provider: LLMProvider,
                              query: str,
                              agent_name: str) -> LLMResponse:
        """
        Execute query with specified LLM.

        Args:
            llm_provider: LLM provider to use
            query: Query to execute
            agent_name: Name of the agent

        Returns:
            LLMResponse object
        """
        start_time = time.time()

        # Check cache first
        cache_key = f"{llm_provider.value}:{hash(query)}"
        if cache_key in self.cache:
            cached_response = self.cache[cache_key]
            return LLMResponse(
                llm_provider=llm_provider,
                response=cached_response["response"],
                tokens_used=cached_response["tokens_used"],
                cost=cached_response["cost"],
                response_time=time.time() - start_time,
                cached=True
            )

        # Simulate LLM execution (in production, would call actual LLM API)
        response = await self._call_llm_api(llm_provider, query)

        response_time = time.time() - start_time

        # Calculate metrics
        tokens_used = len(response.split()) * 1.3  # Rough estimate
        config = get_llm_config(llm_provider)
        cost = tokens_used * config.get("cost_per_token", 0.0)

        llm_response = LLMResponse(
            llm_provider=llm_provider,
            response=response,
            tokens_used=int(tokens_used),
            cost=round(cost, 6),
            response_time=round(response_time, 2)
        )

        # Cache the result
        cache_config = get_cache_config(llm_provider)
        self.cache[cache_key] = {
            "response": response,
            "tokens_used": int(tokens_used),
            "cost": round(cost, 6),
            "timestamp": time.time(),
            "ttl": cache_config["ttl"]
        )

        return llm_response

    async def _call_llm_api(self, llm_provider: LLMProvider, query: str) -> str:
        """
        Call LLM API (simulated).

        In production, this would integrate with actual LLM APIs.
        """
        # Simulate API call delay
        config = get_llm_config(llm_provider)
        delay = config.get("avg_response_time", 2.0)
        await asyncio.sleep(min(delay / 10, 0.5))  # Shorter delay for simulation

        # Generate simulated response based on LLM
        llm_name = config.get("name", "LLM")

        return f"[{llm_name}] Response to: {query[:100]}{'...' if len(query) > 100 else ''}"

    async def execute_with_fallback(self,
                                   query: str,
                                   agent_name: str,
                                   budget_mode: str = "balanced") -> LLMResponse:
        """
        Execute query with automatic fallback on failure.

        Args:
            query: Query to execute
            agent_name: Name of the agent
            budget_mode: Cost optimization mode

        Returns:
            LLMResponse object
        """
        # Route query to optimal LLM
        optimal_llm, classification = await self.route_query(query, agent_name, budget_mode)

        # Get agent configuration
        agent_config = get_agent_config(agent_name)

        # Try primary LLM first
        try:
            response = await self.execute_with_llm(optimal_llm, query, agent_name)
            return response

        except Exception as e:
            print(f"Primary LLM {optimal_llm.value} failed: {e}")

            # Fall back to backup LLM
            if agent_config and "backup" in agent_config:
                backup_llm = agent_config["backup"]
                try:
                    response = await self.execute_with_llm(backup_llm, query, agent_name)
                    response.fallback_used = True
                    return response
                except Exception as e2:
                    print(f"Backup LLM {backup_llm.value} also failed: {e2}")

            # If all LLMs fail, return error response
            return LLMResponse(
                llm_provider=optimal_llm,
                response=f"Error: All LLMs failed. Primary: {optimal_llm.value}",
                tokens_used=0,
                cost=0.0,
                response_time=0.0,
                fallback_used=True
            )

    async def execute_parallel_queries(self,
                                      queries: List[str],
                                      agent_name: str,
                                      budget_mode: str = "balanced") -> List[LLMResponse]:
        """
        Execute multiple queries in parallel.

        Args:
            queries: List of queries to execute
            agent_name: Name of the agent
            budget_mode: Cost optimization mode

        Returns:
            List of LLMResponse objects
        """
        # Create tasks for parallel execution
        tasks = []
        for query in queries:
            task = self.execute_with_fallback(query, agent_name, budget_mode)
            tasks.append(task)

        # Execute all queries in parallel
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Filter out exceptions
        responses = []
        for result in results:
            if isinstance(result, Exception):
                # Create error response
                responses.append(LLMResponse(
                    llm_provider=LLMProvider.QWEN3_32B,
                    response=f"Error: {str(result)}",
                    tokens_used=0,
                    cost=0.0,
                    response_time=0.0
                ))
            else:
                responses.append(result)

        return responses

    def get_routing_explanation(self,
                               classification: QueryClassification,
                               selected_llm: LLMProvider,
                               agent_name: str) -> str:
        """
        Get explanation for why an LLM was selected.

        Args:
            classification: Query classification
            selected_llm: Selected LLM provider
            agent_name: Name of the agent

        Returns:
            Explanation string
        """
        llm_config = get_llm_config(selected_llm)
        agent_config = get_agent_config(agent_name)

        explanation = []

        # Query characteristics
        explanation.append(f"Query Type: {classification.query_type.value}")
        explanation.append(f"Complexity: {classification.complexity.value}")
        explanation.append(f"Domain: {classification.domain}")

        # Why this LLM
        explanation.append(f"\nSelected LLM: {llm_config.get('name', selected_llm.value)}")

        reasons = []

        if classification.is_multimodal:
            reasons.append("- Query requires multimodal capabilities")
        elif classification.requires_long_context:
            reasons.append("- Query requires long context window")
        elif classification.requires_thinking:
            reasons.append("- Query requires complex reasoning (thinking mode)")
        elif classification.complexity == QueryComplexity.SIMPLE:
            reasons.append("- Simple query - optimized for speed and cost")
        else:
            reasons.append("- Balanced selection for accuracy and efficiency")

        if agent_config:
            reasons.append(f"- Agent '{agent_name}' primary LLM")

        explanation.append("\nReasons:")
        explanation.extend(reasons)

        # Performance expectations
        explanation.append(f"\nExpected Response Time: {llm_config.get('avg_response_time', 2.0)}s")
        explanation.append(f"Estimated Cost: ~${estimate_query_cost('', selected_llm):.6f} per query")

        return "\n".join(explanation)


class MultiAgentOrchestrator:
    """Orchestrates queries across multiple agents."""

    def __init__(self):
        """Initialize the orchestrator."""
        self.router = LLMRouter()

    async def process_complex_query(self, query: str) -> Dict[str, Any]:
        """
        Process a complex query by decomposing it into sub-queries.

        Args:
            query: Complex query to process

        Returns:
            Dictionary with results from multiple agents
        """
        # In production, would use LLM to decompose query
        # For now, simulate decomposition
        sub_queries = self._decompose_query(query)

        # Route each sub-query to appropriate agent
        results = {}
        for sub_query in sub_queries:
            agent_name = self._identify_agent(sub_query)
            result = await self.router.execute_with_fallback(sub_query, agent_name)
            results[agent_name] = {
                "query": sub_query,
                "response": result.response,
                "llm_used": result.llm_provider.value,
                "cost": result.cost,
                "response_time": result.response_time
            }

        return {
            "original_query": query,
            "sub_queries": len(sub_queries),
            "results": results,
            "total_cost": sum(r["cost"] for r in results.values()),
            "total_time": max(r["response_time"] for r in results.values())
        }

    def _decompose_query(self, query: str) -> List[str]:
        """
        Decompose complex query into sub-queries (simulated).

        Args:
            query: Complex query to decompose

        Returns:
            List of sub-queries
        """
        # In production, would use LLM for intelligent decomposition
        # For now, return simulated decomposition
        if "weather" in query.lower() and "tbs" in query.lower():
            return [
                "Get weather forecast for next 7 days",
                "Analyze TBS production trends",
                "Calculate weather impact on TBS"
            ]
        elif "forecast" in query.lower():
            return [
                "Generate production forecast",
                "Calculate confidence intervals",
                "Provide scenarios"
            ]
        else:
            return [query]

    def _identify_agent(self, query: str) -> str:
        """
        Identify which agent should handle a query.

        Args:
            query: Query to analyze

        Returns:
            Agent name
        """
        query_lower = query.lower()

        if "weather" in query_lower or "irrigation" in query_lower:
            return "weather_irrigation_agent"
        elif "forecast" in query_lower:
            return "forecasting_agent"
        elif "tbs" in query_lower:
            return "tbs_production_agent"
        elif "budget" in query_lower or "cost" in query_lower:
            return "budget_agent"
        elif "hr" in query_lower or "productivity" in query_lower:
            return "hr_productivity_agent"
        else:
            return "query_bot"
