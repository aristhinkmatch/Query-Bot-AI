"""
LLM Configuration - Task 8
Palm Plantation Intelligence System

This module defines configuration settings for multiple LLM providers,
routing logic, and optimization parameters.
"""

from typing import Dict, List, Optional
from enum import Enum


class LLMProvider(Enum):
    """Supported LLM providers."""
    QWEN3_32B = "qwen3-32b"
    QWEN3_235B = "qwen3-235b"
    GPT_OSS_20B = "gpt-oss-20b"
    NEMOTRON = "nemotron"
    LLAMA4 = "llama4"


class QueryComplexity(Enum):
    """Query complexity levels."""
    SIMPLE = "simple"
    MODERATE = "moderate"
    COMPLEX = "complex"
    VERY_COMPLEX = "very_complex"


class QueryType(Enum):
    """Query type classifications."""
    TBS_PRODUCTION = "tbs"
    CPO_YIELD = "cpo"
    PK_YIELD = "pk"
    BUDGET = "budget"
    SUPPLY_CHAIN = "supply_chain"
    FORECASTING = "forecasting"
    WEATHER = "weather"
    HR = "hr"
    GENERAL = "general"
    MULTIMODAL = "multimodal"
    EXECUTIVE = "executive"


# LLM Configuration
LLM_CONFIGS = {
    LLMProvider.QWEN3_32B: {
        "name": "Qwen3-32B",
        "provider": "groq",
        "max_tokens": 32768,
        "context_window": 32768,
        "thinking_mode": False,
        "cost_per_token": 0.00015,
        "avg_response_time": 1.5,
        "strengths": ["General queries", "SQL generation", "Fast responses"],
        "limitations": ["Limited reasoning depth", "Smaller context"],
        "suitable_for": [
            QueryType.TBS_PRODUCTION,
            QueryType.BUDGET,
            QueryType.HR,
            QueryType.WEATHER,
            QueryType.GENERAL
        ]
    },

    LLMProvider.QWEN3_235B: {
        "name": "Qwen3-235B",
        "provider": "groq",
        "max_tokens": 131072,
        "context_window": 131072,
        "thinking_mode": True,
        "cost_per_token": 0.0006,
        "avg_response_time": 4.5,
        "strengths": ["Complex reasoning", "Forecasting", "Multi-variable analysis"],
        "limitations": ["Higher cost", "Slower response"],
        "suitable_for": [
            QueryType.CPO_YIELD,
            QueryType.PK_YIELD,
            QueryType.SUPPLY_CHAIN,
            QueryType.FORECASTING,
            QueryType.BUDGET
        ]
    },

    LLMProvider.GPT_OSS_20B: {
        "name": "GPT-OSS-20B",
        "provider": "groq",
        "max_tokens": 32768,
        "context_window": 32768,
        "thinking_mode": False,
        "cost_per_token": 0.00008,
        "avg_response_time": 0.8,
        "strengths": ["Fastest responses", "Lowest cost", "Operational queries"],
        "limitations": ["Less accurate for complex tasks"],
        "suitable_for": [
            QueryType.TBS_PRODUCTION,
            QueryType.HR,
            QueryType.WEATHER,
            QueryType.GENERAL
        ]
    },

    LLMProvider.NEMOTRON: {
        "name": "Nemotron",
        "provider": "nvidia",
        "max_tokens": 131072,
        "context_window": 131072,
        "thinking_mode": False,
        "cost_per_token": 0.0004,
        "avg_response_time": 3.0,
        "strengths": ["Multimodal", "Chart analysis", "Document OCR", "Image understanding"],
        "limitations": ["Specialized use case"],
        "suitable_for": [
            QueryType.MULTIMODAL,
            QueryType.EXECUTIVE
        ]
    },

    LLMProvider.LLAMA4: {
        "name": "Llama 4",
        "provider": "meta",
        "max_tokens": 1048576,  # 1M tokens
        "context_window": 1048576,
        "thinking_mode": False,
        "cost_per_token": 0.0005,
        "avg_response_time": 6.0,
        "strengths": ["1M context window", "Long documents", "Executive summaries"],
        "limitations": ["Expensive", "Slow"],
        "suitable_for": [
            QueryType.EXECUTIVE,
            QueryType.FORECASTING
        ]
    }
}


# Agent-LLM Mapping
AGENT_LLM_MAP = {
    "query_bot": {
        "primary": LLMProvider.QWEN3_32B,
        "backup": LLMProvider.GPT_OSS_20B,
        "use_cases": ["General queries", "Simple SQL", "Basic analytics"],
        "cost_priority": "balanced",
        "performance_priority": "balanced"
    },

    "forecasting_agent": {
        "primary": LLMProvider.QWEN3_235B,
        "mode": "thinking",
        "backup": LLMProvider.LLAMA4,
        "use_cases": ["Time-series forecasting", "Complex predictions", "Scenario planning"],
        "cost_priority": "performance",
        "performance_priority": "accuracy"
    },

    "yield_optimization_agent": {
        "primary": LLMProvider.QWEN3_235B,
        "mode": "thinking",
        "backup": LLMProvider.QWEN3_32B,
        "use_cases": ["CPO extraction optimization", "Complex calculations", "Multi-variable analysis"],
        "cost_priority": "performance",
        "performance_priority": "accuracy"
    },

    "supply_chain_agent": {
        "primary": LLMProvider.QWEN3_235B,
        "backup": LLMProvider.GPT_OSS_20B,
        "use_cases": ["Supplier analysis", "Cost optimization", "Risk assessment"],
        "cost_priority": "balanced",
        "performance_priority": "accuracy"
    },

    "tbs_production_agent": {
        "primary": LLMProvider.GPT_OSS_20B,
        "backup": LLMProvider.QWEN3_32B,
        "use_cases": ["Daily TBS", "Quick checks", "Field queries"],
        "cost_priority": "low",
        "performance_priority": "speed"
    },

    "budget_agent": {
        "primary": LLMProvider.QWEN3_235B,
        "backup": LLMProvider.GPT_OSS_20B,
        "use_cases": ["Variance analysis", "Complex budget", "Financial calculations"],
        "cost_priority": "balanced",
        "performance_priority": "accuracy"
    },

    "hr_productivity_agent": {
        "primary": LLMProvider.GPT_OSS_20B,
        "backup": LLMProvider.QWEN3_32B,
        "use_cases": ["Productivity metrics", "Team comparison", "Simple reports"],
        "cost_priority": "low",
        "performance_priority": "speed"
    },

    "weather_irrigation_agent": {
        "primary": LLMProvider.GPT_OSS_20B,
        "backup": LLMProvider.QWEN3_32B,
        "use_cases": ["Weather correlation", "Quick analysis", "Forecast summary"],
        "cost_priority": "low",
        "performance_priority": "speed"
    },

    "visual_analytics_agent": {
        "primary": LLMProvider.NEMOTRON,
        "backup": LLMProvider.QWEN3_235B,
        "use_cases": ["Chart analysis", "Document OCR", "Image understanding"],
        "cost_priority": "performance",
        "performance_priority": "multimodal"
    },

    "executive_dashboard_agent": {
        "primary": LLMProvider.LLAMA4,
        "backup": LLMProvider.QWEN3_235B,
        "use_cases": ["Strategic analysis", "Long reports", "Executive summaries"],
        "cost_priority": "performance",
        "performance_priority": "context"
    }
}


# Caching Strategy
CACHE_STRATEGY = {
    LLMProvider.GPT_OSS_20B: {"ttl": 300, "tier": "hot"},      # 5 min cache (fast queries)
    LLMProvider.QWEN3_32B: {"ttl": 600, "tier": "hot"},       # 10 min cache (default)
    LLMProvider.QWEN3_235B: {"ttl": 3600, "tier": "warm"},    # 1 hour cache (complex)
    LLMProvider.NEMOTRON: {"ttl": 1800, "tier": "warm"},      # 30 min cache (multimodal)
    LLMProvider.LLAMA4: {"ttl": 7200, "tier": "cold"}         # 2 hour cache (long analysis)
}


# Query Classification Rules
QUERY_CLASSIFICATION_RULES = {
    # Simple queries (gpt-oss-20b)
    "simple_indicators": [
        "show me today's",
        "what is the current",
        "how many",
        "quick check",
        "simple query"
    ],

    # Complex queries (qwen3-235b)
    "complex_indicators": [
        "analyze",
        "forecast",
        "predict",
        "trend",
        "correlation",
        "optimize",
        "compare multiple",
        "scenario",
        "what if",
        "complex calculation"
    ],

    # Multimodal queries (nemotron)
    "multimodal_indicators": [
        "chart",
        "graph",
        "image",
        "picture",
        "document",
        "pdf",
        "ocr",
        "visualize",
        "analyze this chart"
    ],

    # High-context queries (llama4)
    "high_context_indicators": [
        "executive summary",
        "comprehensive report",
        "long-term strategy",
        "annual report",
        "strategic plan",
        "detailed analysis",
        "full report"
    ]
}


# Cost Optimization Settings
COST_OPTIMIZATION = {
    "budget_modes": {
        "low": {
            "preferred_llm": LLMProvider.GPT_OSS_20B,
            "max_cost_per_token": 0.0001,
            "description": "Minimize costs, acceptable quality loss"
        },
        "balanced": {
            "preferred_llm": LLMProvider.QWEN3_32B,
            "max_cost_per_token": 0.0002,
            "description": "Balance between cost and quality"
        },
        "performance": {
            "preferred_llm": LLMProvider.QWEN3_235B,
            "max_cost_per_token": 0.0007,
            "description": "Prioritize quality over cost"
        }
    },
    "cost_thresholds": {
        "warning": 100.0,      # USD per day
        "critical": 200.0      # USD per day
    }
}


# Performance Optimization Settings
PERFORMANCE_OPTIMIZATION = {
    "response_time_targets": {
        LLMProvider.GPT_OSS_20B: 2.0,
        LLMProvider.QWEN3_32B: 3.0,
        LLMProvider.QWEN3_235B: 6.0,
        LLMProvider.NEMOTRON: 5.0,
        LLMProvider.LLAMA4: 10.0
    },
    "parallel_processing": {
        "max_concurrent": 10,
        "timeout": 30.0
    },
    "fallback_timeout": {
        LLMProvider.GPT_OSS_20B: 5.0,
        LLMProvider.QWEN3_32B: 8.0,
        LLMProvider.QWEN3_235B: 15.0,
        LLMProvider.NEMOTRON: 12.0,
        LLMProvider.LLAMA4: 25.0
    }
}


# Routing Decision Weights
ROUTING_WEIGHTS = {
    "query_complexity": 0.3,
    "domain_match": 0.25,
    "cost_optimization": 0.2,
    "performance_requirements": 0.15,
    "context_length": 0.1
}


def get_llm_config(llm_provider: LLMProvider) -> Dict:
    """Get configuration for a specific LLM."""
    return LLM_CONFIGS.get(llm_provider, {})


def get_agent_config(agent_name: str) -> Optional[Dict]:
    """Get configuration for a specific agent."""
    return AGENT_LLM_MAP.get(agent_name)


def get_cache_config(llm_provider: LLMProvider) -> Dict:
    """Get cache configuration for an LLM."""
    return CACHE_STRATEGY.get(llm_provider, {"ttl": 600, "tier": "hot"})


def get_available_llms() -> List[LLMProvider]:
    """Get list of available LLM providers."""
    return list(LLM_CONFIGS.keys())


def is_multimodal_query(query: str) -> bool:
    """Check if query requires multimodal capabilities."""
    query_lower = query.lower()
    multimodal_keywords = QUERY_CLASSIFICATION_RULES["multimodal_indicators"]
    return any(keyword in query_lower for keyword in multimodal_keywords)


def is_high_context_query(query: str) -> bool:
    """Check if query requires high-context capabilities."""
    query_lower = query.lower()
    high_context_keywords = QUERY_CLASSIFICATION_RULES["high_context_indicators"]
    return any(keyword in query_lower for keyword in high_context_keywords)


def is_simple_query(query: str) -> bool:
    """Check if query is simple enough for fast LLM."""
    query_lower = query.lower()
    simple_keywords = QUERY_CLASSIFICATION_RULES["simple_indicators"]
    return any(keyword in query_lower for keyword in simple_keywords)


def is_complex_query(query: str) -> bool:
    """Check if query requires complex reasoning."""
    query_lower = query.lower()
    complex_keywords = QUERY_CLASSIFICATION_RULES["complex_indicators"]
    return any(keyword in query_lower for keyword in complex_keywords)


def estimate_query_cost(query: str, llm_provider: LLMProvider) -> float:
    """Estimate cost for processing a query with specific LLM."""
    config = get_llm_config(llm_provider)
    if not config:
        return 0.0

    # Rough estimate: assume 500 tokens for average query
    estimated_tokens = 500
    cost_per_token = config.get("cost_per_token", 0.0)

    return round(estimated_tokens * cost_per_token, 6)


def get_optimal_llm_for_query(query: str,
                             agent_name: str,
                             budget_mode: str = "balanced") -> LLMProvider:
    """Determine optimal LLM for a query."""
    # Get agent configuration
    agent_config = get_agent_config(agent_name)
    if not agent_config:
        return LLMProvider.QWEN3_32B  # Default fallback

    # Check if budget mode overrides
    if budget_mode in COST_OPTIMIZATION["budget_modes"]:
        budget_preference = COST_OPTIMIZATION["budget_modes"][budget_mode]["preferred_llm"]
        # Only use budget preference if it matches agent's suitable LLMs
        return agent_config["primary"]

    # Default to agent's primary LLM
    return agent_config["primary"]
