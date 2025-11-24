"""
LLM Observability - Task 16
Palm Plantation Intelligence System

Specialized observability for LLM performance, cost, accuracy, and reliability
with detailed tracking per LLM provider and agent.
"""

import asyncio
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import statistics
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
    SIMPLE = "simple"
    COMPLEX = "complex"
    ANALYTICAL = "analytical"
    CREATIVE = "creative"
    MULTIMODAL = "multimodal"
    OPERATIONAL = "operational"


@dataclass
class LLMRequestRecord:
    """Individual LLM request record."""
    request_id: str
    llm: LLMProvider
    agent: str
    query_type: QueryType
    timestamp: datetime
    duration: float
    input_tokens: int
    output_tokens: int
    total_tokens: int
    cost: float
    success: bool
    error_message: Optional[str] = None
    quality_score: Optional[float] = None
    metadata: Dict[str, Any] = None

    def to_dict(self) -> Dict[str, Any]:
        result = asdict(self)
        result['llm'] = self.llm.value
        result['query_type'] = self.query_type.value
        result['timestamp'] = self.timestamp.isoformat()
        return result


@dataclass
class LLMMetrics:
    """Aggregated LLM metrics."""
    llm: LLMProvider
    total_requests: int
    successful_requests: int
    failed_requests: int
    success_rate: float
    avg_duration: float
    p50_duration: float
    p95_duration: float
    p99_duration: float
    min_duration: float
    max_duration: float
    total_tokens: int
    total_cost: float
    avg_cost_per_request: float
    avg_tokens_per_request: float
    requests_per_minute: float
    availability: float
    error_rate: float

    def to_dict(self) -> Dict[str, Any]:
        result = asdict(self)
        result['llm'] = self.llm.value
        return result


@dataclass
class LLMComparison:
    """LLM comparison metrics."""
    llm: LLMProvider
    vs_baseline: Dict[str, float]  # Percentage difference
    ranking: Dict[str, int]  # Rank by metric (1 = best)
    recommendation: str

    def to_dict(self) -> Dict[str, Any]:
        result = asdict(self)
        result['llm'] = self.llm.value
        return result


class LLMObservability:
    """
    LLM-specific observability and monitoring.

    Features:
    - Per-LLM performance tracking
    - Cost analysis by LLM and agent
    - Success rate monitoring
    - Latency percentile tracking
    - Token usage analysis
    - LLM comparison and ranking
    - Availability monitoring
    """

    def __init__(self):
        """Initialize LLM observability."""
        self.request_records: List[LLMRequestRecord] = []
        self.metrics_history: Dict[str, List[LLMMetrics]] = {}
        self.baseline_metrics: Dict[LLMProvider, Dict[str, float]] = {}

        # Thresholds
        self.latency_thresholds = {
            LLMProvider.GPT_OSS_20B: 2.0,
            LLMProvider.GEMINI_FLASH: 2.0,
            LLMProvider.QWEN3_32B: 3.0,
            LLMProvider.NEMOTRON: 4.0,
            LLMProvider.QWEN3_235B: 6.0,
            LLMProvider.LLAMA4: 12.0
        }

        # Statistics
        self.stats = {
            "total_requests": 0,
            "total_cost": 0.0,
            "total_tokens": 0,
            "requests_by_llm": {},
            "requests_by_agent": {},
            "avg_quality_score": 0.0
        }

    async def record_request(
        self,
        request: LLMRequestRecord
    ) -> None:
        """
        Record an LLM request.

        Args:
            request: LLM request record
        """
        # Add to records
        self.request_records.append(request)

        # Maintain rolling window (last 10000 requests)
        if len(self.request_records) > 10000:
            self.request_records = self.request_records[-10000:]

        # Update statistics
        self.stats["total_requests"] += 1
        self.stats["total_cost"] += request.cost
        self.stats["total_tokens"] += request.total_tokens

        llm_name = request.llm.value
        self.stats["requests_by_llm"][llm_name] = \
            self.stats["requests_by_llm"].get(llm_name, 0) + 1

        agent_name = request.agent
        self.stats["requests_by_agent"][agent_name] = \
            self.stats["requests_by_agent"].get(agent_name, 0) + 1

        # Update quality score average
        if request.quality_score:
            total_with_quality = sum(
                1 for r in self.request_records
                if r.quality_score is not None
            )
            current_avg = self.stats.get("avg_quality_score", 0)
            if total_with_quality > 1:
                self.stats["avg_quality_score"] = (
                    (current_avg * (total_with_quality - 1) + request.quality_score) / total_with_quality
                )
            else:
                self.stats["avg_quality_score"] = request.quality_score

    async def get_llm_metrics(
        self,
        llm: LLMProvider,
        window_minutes: int = 60
    ) -> Optional[LLMMetrics]:
        """
        Get metrics for a specific LLM.

        Args:
            llm: LLM provider
            window_minutes: Time window in minutes

        Returns:
            LLMMetrics or None if no data
        """
        # Get requests in window
        window_start = datetime.now() - timedelta(minutes=window_minutes)
        window_requests = [
            r for r in self.request_records
            if r.llm == llm and r.timestamp >= window_start
        ]

        if not window_requests:
            return None

        # Calculate metrics
        durations = [r.duration for r in window_requests]
        tokens = [r.total_tokens for r in window_requests]
        costs = [r.cost for r in window_requests]

        sorted_durations = sorted(durations)
        successful = [r for r in window_requests if r.success]
        failed = [r for r in window_requests if not r.success]

        # Calculate requests per minute
        rpm = len(window_requests) / window_minutes

        metrics = LLMMetrics(
            llm=llm,
            total_requests=len(window_requests),
            successful_requests=len(successful),
            failed_requests=len(failed),
            success_rate=len(successful) / len(window_requests) if window_requests else 0,
            avg_duration=statistics.mean(durations),
            p50_duration=self._percentile(sorted_durations, 50),
            p95_duration=self._percentile(sorted_durations, 95),
            p99_duration=self._percentile(sorted_durations, 99),
            min_duration=min(durations) if durations else 0,
            max_duration=max(durations) if durations else 0,
            total_tokens=sum(tokens),
            total_cost=sum(costs),
            avg_cost_per_request=statistics.mean(costs) if costs else 0,
            avg_tokens_per_request=statistics.mean(tokens) if tokens else 0,
            requests_per_minute=rpm,
            availability=self._calculate_availability(window_requests),
            error_rate=len(failed) / len(window_requests) if window_requests else 0
        )

        return metrics

    def _percentile(self, sorted_values: List[float], percentile: int) -> float:
        """Calculate percentile from sorted values."""
        if not sorted_values:
            return 0.0

        index = (percentile / 100.0) * (len(sorted_values) - 1)
        if index.is_integer():
            return sorted_values[int(index)]
        else:
            lower = sorted_values[int(index)]
            upper = sorted_values[int(index) + 1]
            return lower + (upper - lower) * (index - int(index))

    def _calculate_availability(self, requests: List[LLMRequestRecord]) -> float:
        """Calculate availability percentage."""
        if not requests:
            return 100.0

        # Define availability based on error rate and latency SLA
        successful = sum(1 for r in requests if r.success)
        error_rate = 1 - (successful / len(requests))

        # Availability decreases with error rate
        # 99% success = 99% availability, 95% success = 95% availability
        availability = (1 - error_rate) * 100

        return availability

    async def get_all_llm_metrics(
        self,
        window_minutes: int = 60
    ) -> Dict[str, Any]:
        """
        Get metrics for all LLMs.

        Args:
            window_minutes: Time window in minutes

        Returns:
            Dictionary with metrics for all LLMs
        """
        metrics = {}
        for llm in LLMProvider:
            llm_metrics = await self.get_llm_metrics(llm, window_minutes)
            if llm_metrics:
                metrics[llm.value] = llm_metrics.to_dict()

        return {
            "status": "success",
            "window_minutes": window_minutes,
            "timestamp": datetime.now().isoformat(),
            "metrics": metrics
        }

    async def compare_llms(
        self,
        window_minutes: int = 60
    ) -> List[LLMComparison]:
        """
        Compare LLM performance.

        Args:
            window_minutes: Time window in minutes

        Returns:
            List of LLMComparison
        """
        # Get metrics for all LLMs
        all_metrics = {}
        for llm in LLMProvider:
            metrics = await self.get_llm_metrics(llm, window_minutes)
            if metrics:
                all_metrics[llm] = metrics

        if not all_metrics:
            return []

        # Calculate baselines (overall averages)
        baseline = {
            "success_rate": statistics.mean([m.success_rate for m in all_metrics.values()]),
            "avg_duration": statistics.mean([m.avg_duration for m in all_metrics.values()]),
            "avg_cost": statistics.mean([m.avg_cost_per_request for m in all_metrics.values()]),
            "availability": statistics.mean([m.availability for m in all_metrics.values()])
        }

        comparisons = []
        for llm, metrics in all_metrics.items():
            # Calculate percentage differences vs baseline
            vs_baseline = {}
            for metric_name, baseline_value in baseline.items():
                metric_value = getattr(metrics, metric_name)
                if baseline_value > 0:
                    pct_diff = ((metric_value - baseline_value) / baseline_value) * 100
                    vs_baseline[metric_name] = round(pct_diff, 2)

            # Generate ranking
            ranking = {}
            if all_metrics:
                sorted_by_success = sorted(all_metrics.items(), key=lambda x: x[1].success_rate, reverse=True)
                sorted_by_speed = sorted(all_metrics.items(), key=lambda x: x[1].avg_duration)
                sorted_by_cost = sorted(all_metrics.items(), key=lambda x: x[1].avg_cost_per_request)
                sorted_by_availability = sorted(all_metrics.items(), key=lambda x: x[1].availability, reverse=True)

                for i, (l, _) in enumerate(sorted_by_success):
                    if l == llm:
                        ranking["success_rate"] = i + 1

                for i, (l, _) in enumerate(sorted_by_speed):
                    if l == llm:
                        ranking["speed"] = i + 1

                for i, (l, _) in enumerate(sorted_by_cost):
                    if l == llm:
                        ranking["cost_efficiency"] = i + 1

                for i, (l, _) in enumerate(sorted_by_availability):
                    if l == llm:
                        ranking["availability"] = i + 1

            # Generate recommendation
            recommendation = self._generate_recommendation(llm, metrics, vs_baseline, ranking)

            comparisons.append(LLMComparison(
                llm=llm,
                vs_baseline=vs_baseline,
                ranking=ranking,
                recommendation=recommendation
            ))

        return comparisons

    def _generate_recommendation(
        self,
        llm: LLMProvider,
        metrics: LLMMetrics,
        vs_baseline: Dict[str, float],
        ranking: Dict[str, int]
    ) -> str:
        """Generate optimization recommendation for LLM."""
        recommendations = []

        # Performance recommendations
        if metrics.avg_duration > 5.0:
            recommendations.append("High latency - consider for non-urgent queries only")

        if metrics.success_rate < 0.95:
            recommendations.append("Low success rate - enable fallback LLM")

        if vs_baseline.get("cost", 0) > 20:
            recommendations.append("High cost - optimize routing to reduce usage")

        # Usage recommendations based on strengths
        if ranking.get("success_rate", 99) <= 2:
            recommendations.append("Excellent reliability - use for critical queries")

        if ranking.get("speed", 99) <= 2:
            recommendations.append("Fast response - ideal for real-time queries")

        if ranking.get("cost_efficiency", 99) <= 2:
            recommendations.append("Cost-effective - increase usage for simple queries")

        if not recommendations:
            return "Performance within normal range"

        return "; ".join(recommendations)

    async def get_cost_breakdown(
        self,
        window_hours: int = 24
    ) -> Dict[str, Any]:
        """
        Get cost breakdown by LLM and agent.

        Args:
            window_hours: Time window in hours

        Returns:
            Cost breakdown analysis
        """
        window_start = datetime.now() - timedelta(hours=window_hours)
        window_requests = [
            r for r in self.request_records
            if r.timestamp >= window_start
        ]

        # Cost by LLM
        cost_by_llm = {}
        for llm in LLMProvider:
            llm_requests = [r for r in window_requests if r.llm == llm]
            cost_by_llm[llm.value] = {
                "total_cost": sum(r.cost for r in llm_requests),
                "request_count": len(llm_requests),
                "percentage": 0  # Will calculate after
            }

        total_cost = sum(r.cost for r in window_requests)
        if total_cost > 0:
            for llm_data in cost_by_llm.values():
                llm_data["percentage"] = round(
                    (llm_data["total_cost"] / total_cost) * 100, 2
                )

        # Cost by agent
        cost_by_agent = {}
        agents = set(r.agent for r in window_requests)
        for agent in agents:
            agent_requests = [r for r in window_requests if r.agent == agent]
            cost_by_agent[agent] = {
                "total_cost": sum(r.cost for r in agent_requests),
                "request_count": len(agent_requests),
                "avg_cost_per_request": statistics.mean([r.cost for r in agent_requests]) if agent_requests else 0
            }

        # Cost projection
        cost_per_hour = total_cost / window_hours if window_hours > 0 else 0
        projected_daily = cost_per_hour * 24
        projected_monthly = cost_per_hour * 24 * 30

        return {
            "status": "success",
            "window_hours": window_hours,
            "total_cost": round(total_cost, 2),
            "cost_by_llm": cost_by_llm,
            "cost_by_agent": cost_by_agent,
            "projection": {
                "cost_per_hour": round(cost_per_hour, 2),
                "projected_daily": round(projected_daily, 2),
                "projected_monthly": round(projected_monthly, 2)
            },
            "timestamp": datetime.now().isoformat()
        }

    async def detect_anomalies(
        self,
        window_minutes: int = 60
    ) -> List[Dict[str, Any]]:
        """
        Detect anomalies in LLM metrics.

        Args:
            window_minutes: Time window in minutes

        Returns:
            List of detected anomalies
        """
        anomalies = []
        window_start = datetime.now() - timedelta(minutes=window_minutes)

        for llm in LLMProvider:
            llm_requests = [
                r for r in self.request_records
                if r.llm == llm and r.timestamp >= window_start
            ]

            if not llm_requests:
                continue

            # Check latency anomaly
            durations = [r.duration for r in llm_requests]
            avg_duration = statistics.mean(durations)
            threshold = self.latency_thresholds.get(llm, 5.0)

            if avg_duration > threshold * 2:
                anomalies.append({
                    "type": "high_latency",
                    "severity": "high",
                    "llm": llm.value,
                    "message": f"{llm.value} average latency {avg_duration:.2f}s exceeds threshold {threshold:.2f}s",
                    "value": avg_duration,
                    "threshold": threshold
                })

            # Check error rate anomaly
            successful = sum(1 for r in llm_requests if r.success)
            error_rate = 1 - (successful / len(llm_requests))

            if error_rate > 0.05:  # 5% error rate
                anomalies.append({
                    "type": "high_error_rate",
                    "severity": "critical" if error_rate > 0.1 else "high",
                    "llm": llm.value,
                    "message": f"{llm.value} error rate {error_rate:.1%} is elevated",
                    "value": error_rate,
                    "threshold": 0.05
                })

            # Check availability anomaly
            availability = self._calculate_availability(llm_requests)
            if availability < 95.0:
                anomalies.append({
                    "type": "low_availability",
                    "severity": "high",
                    "llm": llm.value,
                    "message": f"{llm.value} availability {availability:.1f}% is below target",
                    "value": availability,
                    "threshold": 95.0
                })

            # Check cost anomaly
            costs = [r.cost for r in llm_requests]
            if len(costs) > 10:
                avg_cost = statistics.mean(costs)
                std_dev = statistics.stdev(costs)
                latest_cost = costs[-1]

                if latest_cost > avg_cost + (3 * std_dev):
                    anomalies.append({
                        "type": "cost_spike",
                        "severity": "medium",
                        "llm": llm.value,
                        "message": f"{llm.value} cost spike detected: ${latest_cost:.4f} vs avg ${avg_cost:.4f}",
                        "value": latest_cost,
                        "baseline": avg_cost
                    })

        return anomalies

    async def get_performance_trends(
        self,
        llm: Optional[LLMProvider] = None,
        hours_back: int = 24
    ) -> Dict[str, Any]:
        """
        Get performance trends over time.

        Args:
            llm: Optional LLM to filter by
            hours_back: Hours to analyze

        Returns:
            Performance trends
        """
        window_start = datetime.now() - timedelta(hours=hours_back)
        window_requests = [
            r for r in self.request_records
            if r.timestamp >= window_start and (llm is None or r.llm == llm)
        ]

        if not window_requests:
            return {
                "status": "no_data",
                "message": "No data available for the specified period"
            }

        # Group by hour
        hourly_data = {}
        for request in window_requests:
            hour_key = request.timestamp.replace(minute=0, second=0, microsecond=0).isoformat()
            if hour_key not in hourly_data:
                hourly_data[hour_key] = {
                    "requests": 0,
                    "total_duration": 0.0,
                    "total_cost": 0.0,
                    "successful": 0
                }

            hourly_data[hour_key]["requests"] += 1
            hourly_data[hour_key]["total_duration"] += request.duration
            hourly_data[hour_key]["total_cost"] += request.cost
            if request.success:
                hourly_data[hour_key]["successful"] += 1

        # Calculate hourly averages
        trends = []
        for hour, data in sorted(hourly_data.items()):
            trends.append({
                "hour": hour,
                "requests": data["requests"],
                "avg_duration": data["total_duration"] / data["requests"] if data["requests"] > 0 else 0,
                "total_cost": data["total_cost"],
                "success_rate": data["successful"] / data["requests"] if data["requests"] > 0 else 0
            })

        return {
            "status": "success",
            "llm": llm.value if llm else "all",
            "hours_back": hours_back,
            "trends": trends
        }

    def get_statistics(self) -> Dict[str, Any]:
        """Get observability statistics."""
        return {
            "status": "success",
            "statistics": self.stats,
            "capabilities": {
                "per_llm_metrics": True,
                "cost_tracking": True,
                "latency_tracking": True,
                "success_rate_monitoring": True,
                "llm_comparison": True,
                "anomaly_detection": True,
                "trend_analysis": True
            },
            "supported_llms": [llm.value for llm in LLMProvider]
        }

    def clear_history(self) -> None:
        """Clear all observability history."""
        self.request_records.clear()
        self.metrics_history.clear()
        self.stats = {
            "total_requests": 0,
            "total_cost": 0.0,
            "total_tokens": 0,
            "requests_by_llm": {},
            "requests_by_agent": {},
            "avg_quality_score": 0.0
        }
