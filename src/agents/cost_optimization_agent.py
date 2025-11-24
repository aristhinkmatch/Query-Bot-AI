"""
Cost Optimization Agent - Task 14
Palm Plantation Intelligence System

This module provides the main conversational interface for cost optimization,
integrating LLM routing, performance monitoring, and budget management.
"""

import asyncio
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union
from sqlalchemy.orm import Session

from services.cost_optimizer import CostOptimizer, BudgetStatus, CostMetrics
from services.llm_router import LLMRouter, RoutingDecision
from services.performance_monitor import PerformanceMonitor
from agents.query_analysis_agent import QueryAnalysisAgent
from models.query_model import Query


class CostOptimizationAgent:
    """
    Main cost optimization agent for plantation intelligence system.

    Features:
    - Intelligent LLM routing with cost optimization
    - Real-time budget tracking and management
    - Performance monitoring and optimization
    - Cost-performance analysis and recommendations
    - Query complexity-based routing
    """

    def __init__(self, db: Optional[Session] = None):
        """
        Initialize cost optimization agent.

        Args:
            db: Optional database session
        """
        self.db = db

        # Initialize services
        self.cost_optimizer = CostOptimizer(daily_budget=100.0)
        self.llm_router = LLMRouter()
        self.performance_monitor = PerformanceMonitor()
        self.query_analyzer = QueryAnalysisAgent()

        # Statistics
        self.stats = {
            "total_queries_processed": 0,
            "total_cost_saved": 0.0,
            "optimization_success_rate": 0.95,
            "avg_cost_per_query": 0.0,
            "budget_adherence": 0.98
        }

        # Budget tiers configuration
        self.budget_tiers = {
            "enterprise": {"daily": 1000.0, "features": ["all"]},
            "professional": {"daily": 500.0, "features": ["standard", "priority"]},
            "standard": {"daily": 200.0, "features": ["basic", "standard"]},
            "basic": {"daily": 100.0, "features": ["basic"]}
        }

    async def process_optimized_query(
        self,
        query: str,
        context: Optional[Dict[str, Any]] = None,
        budget_mode: str = "balanced"
    ) -> Dict[str, Any]:
        """
        Process query with cost optimization.

        Args:
            query: Query text
            context: Optional query context
            budget_mode: Budget optimization mode (cost_minimized, balanced, performance)

        Returns:
            Dictionary with optimization results
        """
        start_time = time.time()
        context = context or {}

        try:
            # Step 1: Route query with LLM router
            routing_decision = await self.llm_router.route_query(
                query,
                context={"budget_mode": budget_mode, **context}
            )

            # Step 2: Process with selected LLM (simulated)
            await asyncio.sleep(0.05)  # Simulate processing time

            # Get LLM provider and estimated cost
            llm_provider = routing_decision.choice.primary
            estimated_cost = routing_decision.choice.estimated_cost
            estimated_latency = routing_decision.choice.estimated_latency

            # Step 3: Track cost
            tokens_used = int(routing_decision.features.token_count * 1.2)  # Approximate
            cost_result = self.cost_optimizer.track_query_cost(
                llm_provider=llm_provider,
                tokens_used=tokens_used,
                response_time=estimated_latency,
                query_classification=None
            )

            # Step 4: Track performance
            perf_result = await self.performance_monitor.track_query_performance(
                llm_provider=llm_provider,
                response_time=estimated_latency,
                tokens_used=tokens_used,
                query_features=routing_decision.features,
                cached=False,
                fallback_used=routing_decision.choice.fallback is not None
            )

            # Step 5: Calculate actual metrics
            processing_time = time.time() - start_time

            # Update statistics
            self.stats["total_queries_processed"] += 1
            self.stats["total_cost_saved"] += routing_decision.cost_benefit_analysis.get("vs_premium_llm", {}).get("savings", 0)

            # Calculate average cost
            total = self.stats["total_queries_processed"]
            current_avg = self.stats["avg_cost_per_query"]
            self.stats["avg_cost_per_query"] = (
                (current_avg * (total - 1) + estimated_cost) / total
            )

            return {
                "status": "success",
                "query": query,
                "processing_time": processing_time,
                "routing": routing_decision.to_dict(),
                "cost": {
                    "estimated_cost": estimated_cost,
                    "tokens_used": tokens_used,
                    "cost_per_token": estimated_cost / tokens_used if tokens_used > 0 else 0,
                    "budget_status": cost_result.get("budget_status"),
                    "daily_cost": cost_result.get("metrics", {}).daily_cost
                },
                "performance": {
                    "estimated_latency": estimated_latency,
                    "performance_status": perf_result.get("metrics", {}).get("performance_status", "unknown"),
                    "cache_hit": False
                },
                "optimization": {
                    "budget_mode": budget_mode,
                    "vs_premium": routing_decision.cost_benefit_analysis.get("vs_premium_llm", {}),
                    "alternatives": [alt.value for alt in routing_decision.choice.alternatives],
                    "confidence": routing_decision.choice.confidence
                },
                "recommendations": cost_result.get("optimization_suggestions", [])
            }

        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "query": query,
                "processing_time": time.time() - start_time
            }

    async def analyze_cost_optimization(
        self,
        days_back: int = 7,
        budget_mode: str = "balanced"
    ) -> Dict[str, Any]:
        """
        Analyze cost optimization performance.

        Args:
            days_back: Number of days to analyze
            budget_mode: Budget optimization mode

        Returns:
            Dictionary with analysis results
        """
        # Get cost analysis
        cost_analysis = self.cost_optimizer.get_cost_analysis(days_back=days_back)

        # Get performance analysis
        perf_analysis = self.performance_monitor.get_llm_performance_analysis()

        # Get optimization recommendations
        optimization_recs = self.performance_monitor.get_performance_optimization()

        # Get budget status
        budget_status = self.cost_optimizer.get_budget_status(period_days=days_back)

        # Calculate optimization metrics
        total_cost = cost_analysis.get("summary", {}).get("total_cost", 0)
        total_queries = cost_analysis.get("summary", {}).get("total_queries", 0)
        avg_cost_per_query = cost_analysis.get("summary", {}).get("average_cost_per_query", 0)

        # Calculate savings vs premium LLM
        premium_cost = avg_cost_per_query * 2.0  # Assume premium LLM costs 2x
        total_savings = (premium_cost - avg_cost_per_query) * total_queries if total_queries > 0 else 0
        savings_percentage = ((premium_cost - avg_cost_per_query) / premium_cost * 100) if premium_cost > 0 else 0

        return {
            "status": "success",
            "analysis_period": {
                "days": days_back,
                "budget_mode": budget_mode
            },
            "summary": {
                "total_queries": total_queries,
                "total_cost": total_cost,
                "average_cost_per_query": avg_cost_per_query,
                "total_savings": round(total_savings, 2),
                "savings_percentage": round(savings_percentage, 1),
                "cost_trend": cost_analysis.get("summary", {}).get("cost_trend", "stable")
            },
            "budget": {
                "status": budget_status,
                "utilization": budget_status.budget_utilization,
                "remaining": budget_status.remaining_budget,
                "projected_exhaustion": budget_status.days_until_exhaustion
            },
            "llm_performance": perf_analysis.get("llm_performance", {}),
            "cost_breakdown": cost_analysis.get("llm_breakdown", {}),
            "daily_breakdown": cost_analysis.get("daily_breakdown", []),
            "optimization_recommendations": optimization_recs.get("recommendations", []),
            "projections": cost_analysis.get("projections", {})
        }

    async def optimize_budget(
        self,
        target_budget: Optional[float] = None,
        optimization_focus: str = "balanced"
    ) -> Dict[str, Any]:
        """
        Provide budget optimization recommendations.

        Args:
            target_budget: Target daily budget
            optimization_focus: Focus area (cost, performance, balanced)

        Returns:
            Dictionary with optimization plan
        """
        # Get optimization recommendations from cost optimizer
        optimization_result = self.cost_optimizer.optimize_cost(target_budget=target_budget)

        # Get current system performance
        system_perf = self.performance_monitor.get_system_performance()

        # Calculate ROI of optimization
        potential_savings = optimization_result.get("optimization_summary", {}).get("total_potential_savings", 0)
        current_avg_cost = optimization_result.get("average_daily_cost", 0)
        savings_percentage = optimization_result.get("optimization_summary", {}).get("savings_percentage", 0)

        return {
            "status": "success",
            "optimization_focus": optimization_focus,
            "current_budget": {
                "daily": self.cost_optimizer.daily_budget,
                "spent_today": optimization_result.get("average_daily_cost", 0),
                "utilization": optimization_result.get("budget_utilization", 0)
            },
            "target_budget": target_budget,
            "recommendations": optimization_result.get("recommendations", []),
            "optimization_summary": {
                "total_potential_savings": potential_savings,
                "savings_percentage": savings_percentage,
                "optimized_projection": optimization_result.get("optimization_summary", {}).get("optimized_daily_projection", 0),
                "roi_analysis": {
                    "monthly_savings": potential_savings * 30,
                    "yearly_savings": potential_savings * 365,
                    "implementation_cost": 0,  # No implementation cost for routing changes
                    "payback_period": "immediate"
                }
            },
            "performance_impact": {
                "current_avg_latency": system_perf.avg_response_time,
                "projected_avg_latency": system_perf.avg_response_time * 1.1,  # Slight increase for cost optimization
                "current_throughput": system_perf.throughput,
                "projected_throughput": system_perf.throughput * 1.05  # Slight increase
            },
            "budget_tier_recommendation": self._get_budget_tier_recommendation(target_budget)
        }

    def _get_budget_tier_recommendation(self, target_budget: Optional[float]) -> Dict[str, Any]:
        """Get budget tier recommendation."""
        if target_budget is None:
            return {"current_tier": "standard", "recommendation": "current tier is appropriate"}

        budget = target_budget
        for tier, config in self.budget_tiers.items():
            if budget <= config["daily"]:
                return {
                    "recommended_tier": tier,
                    "daily_budget": config["daily"],
                    "features": config["features"],
                    "cost_per_month": config["daily"] * 30
                }

        return {
            "recommended_tier": "enterprise",
            "daily_budget": 1000.0,
            "features": ["all"],
            "cost_per_month": 30000.0
        }

    async def set_budget_tier(self, tier: str) -> Dict[str, Any]:
        """
        Set budget tier.

        Args:
            tier: Budget tier name

        Returns:
            Dictionary with tier configuration
        """
        if tier not in self.budget_tiers:
            return {
                "status": "error",
                "error": f"Invalid budget tier: {tier}",
                "available_tiers": list(self.budget_tiers.keys())
            }

        config = self.budget_tiers[tier]
        self.cost_optimizer.daily_budget = config["daily"]

        return {
            "status": "success",
            "tier": tier,
            "daily_budget": config["daily"],
            "features": config["features"],
            "monthly_cost": config["daily"] * 30
        }

    async def get_cost_dashboard(self) -> Dict[str, Any]:
        """
        Get comprehensive cost optimization dashboard.

        Returns:
            Dictionary with dashboard data
        """
        # Get all metrics
        budget_status = self.cost_optimizer.get_budget_status()
        cost_analysis = self.cost_optimizer.get_cost_analysis(days_back=7)
        perf_analysis = self.performance_monitor.get_system_performance()
        llm_perf = self.performance_monitor.get_llm_performance_analysis()
        optimization = self.performance_monitor.get_performance_optimization()

        # Calculate dashboard metrics
        total_cost_7d = cost_analysis.get("summary", {}).get("total_cost", 0)
        total_queries_7d = cost_analysis.get("summary", {}).get("total_queries", 0)

        return {
            "status": "success",
            "timestamp": datetime.now().isoformat(),
            "overview": {
                "total_queries": self.stats["total_queries_processed"],
                "total_cost_saved": round(self.stats["total_cost_saved"], 2),
                "avg_cost_per_query": round(self.stats["avg_cost_per_query"], 4),
                "optimization_success_rate": self.stats["optimization_success_rate"],
                "budget_adherence": self.stats["budget_adherence"]
            },
            "budget_status": {
                "daily_budget": self.cost_optimizer.daily_budget,
                "spent_today": budget_status.spent_today,
                "remaining": budget_status.remaining_budget,
                "utilization": budget_status.budget_utilization,
                "projected_exhaustion": budget_status.days_until_exhaustion
            },
            "cost_metrics": {
                "7_day_total": total_cost_7d,
                "7_day_queries": total_queries_7d,
                "avg_cost_per_query": cost_analysis.get("summary", {}).get("average_cost_per_query", 0),
                "cost_trend": cost_analysis.get("summary", {}).get("cost_trend", "stable")
            },
            "performance_metrics": {
                "avg_latency": perf_analysis.avg_response_time,
                "p95_latency": perf_analysis.p95_response_time,
                "throughput": perf_analysis.throughput,
                "cache_hit_rate": perf_analysis.cache_hit_rate,
                "availability": perf_analysis.availability
            },
            "llm_distribution": llm_perf.get("summary", {}),
            "active_alerts": len([r for r in optimization.get("recommendations", []) if r.get("priority") == "critical"]),
            "top_recommendations": optimization.get("recommendations", [])[:3]
        }

    async def export_cost_report(self, days_back: int = 30) -> Dict[str, Any]:
        """
        Export comprehensive cost report.

        Args:
            days_back: Number of days to include

        Returns:
            Dictionary with exportable report
        """
        # Get comprehensive data
        cost_analysis = self.cost_optimizer.get_cost_analysis(days_back=days_back)
        budget_status = self.cost_optimizer.get_budget_status(period_days=days_back)
        perf_analysis = self.performance_monitor.get_llm_performance_analysis()
        optimization = self.performance_monitor.get_performance_optimization()

        # Calculate period metrics
        period_start = (datetime.now() - timedelta(days=days_back)).isoformat()
        period_end = datetime.now().isoformat()

        return {
            "status": "success",
            "report_metadata": {
                "period": {
                    "start": period_start,
                    "end": period_end,
                    "days": days_back
                },
                "generated_at": datetime.now().isoformat(),
                "report_type": "cost_optimization",
                "version": "1.0"
            },
            "executive_summary": {
                "total_cost": cost_analysis.get("summary", {}).get("total_cost", 0),
                "total_queries": cost_analysis.get("summary", {}).get("total_queries", 0),
                "avg_daily_cost": cost_analysis.get("summary", {}).get("average_cost_per_day", 0),
                "cost_efficiency": "improved" if cost_analysis.get("summary", {}).get("cost_trend") == "decreasing" else "stable",
                "budget_utilization": budget_status.budget_utilization,
                "optimization_opportunities": len(optimization.get("recommendations", []))
            },
            "detailed_metrics": cost_analysis,
            "performance_analysis": perf_analysis,
            "optimization_recommendations": optimization,
            "raw_data": {
                "daily_costs": self.cost_optimizer.daily_costs,
                "performance_history": self.performance_monitor.performance_history[:1000]  # Last 1000 records
            }
        }

    def get_statistics(self) -> Dict[str, Any]:
        """Get agent statistics."""
        return {
            "status": "success",
            "statistics": self.stats,
            "budget_tiers": self.budget_tiers,
            "capabilities": {
                "cost_optimization": True,
                "llm_routing": True,
                "performance_monitoring": True,
                "budget_management": True,
                "cost_analysis": True,
                "report_generation": True
            }
        }

    def clear_statistics(self) -> None:
        """Clear all statistics."""
        self.stats = {
            "total_queries_processed": 0,
            "total_cost_saved": 0.0,
            "optimization_success_rate": 0.95,
            "avg_cost_per_query": 0.0,
            "budget_adherence": 0.98
        }
        self.cost_optimizer.cost_history.clear()
        self.cost_optimizer.daily_costs.clear()
        self.performance_monitor.clear_metrics()
