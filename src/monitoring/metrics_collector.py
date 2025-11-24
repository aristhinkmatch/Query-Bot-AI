"""
Metrics Collector - Task 16
Palm Plantation Intelligence System

Collects and aggregates metrics from all LLMs, agents, and system components
for comprehensive monitoring and observability.
"""

import asyncio
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict, field
from enum import Enum
import statistics
import json


class MetricType(Enum):
    """Metric types."""
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    SUMMARY = "summary"


@dataclass
class MetricDataPoint:
    """Individual metric data point."""
    timestamp: datetime
    name: str
    value: float
    labels: Dict[str, str]
    metric_type: MetricType

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp.isoformat(),
            "name": self.name,
            "value": self.value,
            "labels": self.labels,
            "type": self.metric_type.value
        }


@dataclass
class AggregatedMetric:
    """Aggregated metric over a time window."""
    name: str
    labels: Dict[str, str]
    count: int
    sum: float
    avg: float
    min: float
    max: float
    p50: float
    p95: float
    p99: float
    window_start: datetime
    window_end: datetime

    def to_dict(self) -> Dict[str, Any]:
        result = asdict(self)
        result['window_start'] = self.window_start.isoformat()
        result['window_end'] = self.window_end.isoformat()
        return result


@dataclass
class MetricSeries:
    """Time series of metric data points."""
    name: str
    labels: Dict[str, str]
    metric_type: MetricType
    data_points: List[MetricDataPoint] = field(default_factory=list)
    max_points: int = 1000

    def add_point(self, point: MetricDataPoint) -> None:
        """Add a data point to the series."""
        self.data_points.append(point)
        if len(self.data_points) > self.max_points:
            self.data_points = self.data_points[-self.max_points:]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "labels": self.labels,
            "type": self.metric_type.value,
            "data_points": [dp.to_dict() for dp in self.data_points]
        }


class MetricsCollector:
    """
    Metrics collector for system observability.

    Features:
    - Multi-dimensional metrics (labels)
    - Real-time aggregation
    - Histogram and percentile calculation
    - Automatic data retention
    - Export to Prometheus format
    """

    def __init__(self, collection_interval: int = 10):
        """
        Initialize metrics collector.

        Args:
            collection_interval: Collection interval in seconds
        """
        self.collection_interval = collection_interval
        self.metric_series: Dict[str, MetricSeries] = {}
        self.aggregated_metrics: Dict[str, AggregatedMetric] = {}

        # Statistics
        self.stats = {
            "metrics_collected": 0,
            "data_points_stored": 0,
            "series_count": 0,
            "last_collection": None,
            "errors": 0
        }

    async def record_metric(
        self,
        name: str,
        value: float,
        labels: Optional[Dict[str, str]] = None,
        metric_type: MetricType = MetricType.GAUGE
    ) -> None:
        """
        Record a metric data point.

        Args:
            name: Metric name
            value: Metric value
            labels: Optional labels (dimensions)
            metric_type: Type of metric
        """
        labels = labels or {}

        # Create unique series key
        series_key = self._get_series_key(name, labels)

        # Get or create series
        if series_key not in self.metric_series:
            self.metric_series[series_key] = MetricSeries(
                name=name,
                labels=labels,
                metric_type=metric_type
            )

        # Create data point
        point = MetricDataPoint(
            timestamp=datetime.now(),
            name=name,
            value=value,
            labels=labels,
            metric_type=metric_type
        )

        # Add to series
        self.metric_series[series_key].add_point(point)

        # Update statistics
        self.stats["metrics_collected"] += 1
        self.stats["data_points_stored"] = sum(len(s.data_points) for s in self.metric_series.values())
        self.stats["series_count"] = len(self.metric_series)
        self.stats["last_collection"] = datetime.now()

    def _get_series_key(self, name: str, labels: Dict[str, str]) -> str:
        """Generate unique series key."""
        label_str = ",".join(f"{k}={v}" for k, v in sorted(labels.items()))
        return f"{name}[{label_str}]"

    async def record_counter(
        self,
        name: str,
        value: float = 1.0,
        labels: Optional[Dict[str, str]] = None
    ) -> None:
        """Record a counter metric."""
        await self.record_metric(name, value, labels, MetricType.COUNTER)

    async def record_gauge(
        self,
        name: str,
        value: float,
        labels: Optional[Dict[str, str]] = None
    ) -> None:
        """Record a gauge metric."""
        await self.record_metric(name, value, labels, MetricType.GAUGE)

    async def record_histogram(
        self,
        name: str,
        value: float,
        labels: Optional[Dict[str, str]] = None
    ) -> None:
        """Record a histogram metric."""
        await self.record_metric(name, value, labels, MetricType.HISTOGRAM)

    async def aggregate_metrics(
        self,
        window_minutes: int = 5
    ) -> List[AggregatedMetric]:
        """
        Aggregate metrics over a time window.

        Args:
            window_minutes: Aggregation window in minutes

        Returns:
            List of aggregated metrics
        """
        window_end = datetime.now()
        window_start = window_end - timedelta(minutes=window_minutes)

        aggregated = []

        for series in self.metric_series.values():
            # Get points in window
            points = [
                dp for dp in series.data_points
                if window_start <= dp.timestamp <= window_end
            ]

            if len(points) < 2:
                continue

            values = [p.value for p in points]
            sorted_values = sorted(values)

            # Calculate statistics
            agg = AggregatedMetric(
                name=series.name,
                labels=series.labels,
                count=len(points),
                sum=sum(values),
                avg=statistics.mean(values),
                min=min(values),
                max=max(values),
                p50=self._percentile(sorted_values, 50),
                p95=self._percentile(sorted_values, 95),
                p99=self._percentile(sorted_values, 99),
                window_start=window_start,
                window_end=window_end
            )

            # Store aggregated metric
            agg_key = self._get_series_key(series.name, series.labels)
            self.aggregated_metrics[agg_key] = agg
            aggregated.append(agg)

        return aggregated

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

    def get_metric_series(
        self,
        name: str,
        labels: Optional[Dict[str, str]] = None,
        limit: int = 100
    ) -> Optional[Dict[str, Any]]:
        """
        Get metric series by name and labels.

        Args:
            name: Metric name
            labels: Optional labels
            limit: Maximum data points to return

        Returns:
            Metric series or None if not found
        """
        labels = labels or {}
        series_key = self._get_series_key(name, labels)

        if series_key in self.metric_series:
            series = self.metric_series[series_key]
            return series.to_dict()

        return None

    def get_aggregated_metric(
        self,
        name: str,
        labels: Optional[Dict[str, str]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Get aggregated metric.

        Args:
            name: Metric name
            labels: Optional labels

        Returns:
            Aggregated metric or None
        """
        labels = labels or {}
        agg_key = self._get_series_key(name, labels)

        if agg_key in self.aggregated_metrics:
            return self.aggregated_metrics[agg_key].to_dict()

        return None

    def get_all_metrics(self) -> Dict[str, Any]:
        """Get all metrics."""
        return {
            "status": "success",
            "timestamp": datetime.now().isoformat(),
            "statistics": self.stats,
            "metric_series": {
                name: series.to_dict()
                for name, series in self.metric_series.items()
            },
            "aggregated_metrics": {
                name: agg.to_dict()
                for name, agg in self.aggregated_metrics.items()
            }
        }

    async def export_prometheus_format(self) -> str:
        """
        Export metrics in Prometheus text format.

        Returns:
            Prometheus formatted metrics
        """
        lines = []
        timestamp = int(time.time())

        for series in self.metric_series.values():
            # Add help and type
            lines.append(f"# HELP {series.name} Metric: {series.name}")
            lines.append(f"# TYPE {series.name} {series.metric_type.value}")

            # Add data points
            for point in series.data_points:
                # Build labels
                label_str = ""
                if point.labels:
                    label_parts = [f'{k}="{v}"' for k, v in point.labels.items()]
                    label_str = "{" + ",".join(label_parts) + "}"

                # Add metric line
                lines.append(f"{series.name}{label_str} {point.value} {timestamp}")

        return "\n".join(lines)

    async def get_metric_summary(self, name: str) -> Optional[Dict[str, Any]]:
        """
        Get summary statistics for a metric.

        Args:
            name: Metric name

        Returns:
            Summary statistics
        """
        # Find all series with this name
        matching_series = [
            s for s in self.metric_series.values()
            if s.name == name
        ]

        if not matching_series:
            return None

        # Aggregate across all series
        all_points = []
        for series in matching_series:
            all_points.extend(series.data_points)

        if not all_points:
            return None

        values = [p.value for p in all_points]
        sorted_values = sorted(values)

        return {
            "metric_name": name,
            "series_count": len(matching_series),
            "total_points": len(all_points),
            "statistics": {
                "count": len(values),
                "sum": sum(values),
                "avg": statistics.mean(values),
                "min": min(values),
                "max": max(values),
                "p50": self._percentile(sorted_values, 50),
                "p95": self._percentile(sorted_values, 95),
                "p99": self._percentile(sorted_values, 99)
            },
            "time_range": {
                "start": min(p.timestamp for p in all_points).isoformat(),
                "end": max(p.timestamp for p in all_points).isoformat()
            }
        }

    async def search_metrics(self, pattern: str) -> List[Dict[str, Any]]:
        """
        Search metrics by name pattern.

        Args:
            pattern: Name pattern to search for

        Returns:
            List of matching metrics
        """
        results = []
        for series in self.metric_series.values():
            if pattern in series.name:
                results.append({
                    "name": series.name,
                    "labels": series.labels,
                    "type": series.metric_type.value,
                    "point_count": len(series.data_points),
                    "latest_value": series.data_points[-1].value if series.data_points else None,
                    "latest_timestamp": series.data_points[-1].timestamp.isoformat() if series.data_points else None
                })

        return results

    def clear_metrics(self) -> None:
        """Clear all metrics."""
        self.metric_series.clear()
        self.aggregated_metrics.clear()
        self.stats = {
            "metrics_collected": 0,
            "data_points_stored": 0,
            "series_count": 0,
            "last_collection": None,
            "errors": 0
        }

    def get_statistics(self) -> Dict[str, Any]:
        """Get collector statistics."""
        return {
            "status": "success",
            "statistics": self.stats,
            "capabilities": {
                "metric_types": [t.value for t in MetricType],
                "aggregation": True,
                "prometheus_export": True,
                "search": True,
                "time_series": True
            }
        }


# Global metrics collector instance
GLOBAL_COLLECTOR = MetricsCollector()


# Decorator for automatic metric collection
def monitor_metric(
    name: str,
    metric_type: MetricType = MetricType.GAUGE,
    labels_extractor: Optional[callable] = None
):
    """
    Decorator to automatically monitor function execution.

    Args:
        name: Metric name
        metric_type: Type of metric
        labels_extractor: Function to extract labels from function args
    """
    def decorator(func):
        async def wrapper(*args, **kwargs):
            start_time = time.time()

            try:
                result = await func(*args, **kwargs) if asyncio.iscoroutinefunction(func) else func(*args, **kwargs)

                # Record success
                duration = time.time() - start_time
                labels = {}
                if labels_extractor:
                    labels = labels_extractor(*args, **kwargs)

                await GLOBAL_COLLECTOR.record_histogram(f"{name}_duration_seconds", duration, labels)
                await GLOBAL_COLLECTOR.record_counter(f"{name}_total", 1.0, {"status": "success", **labels})

                return result

            except Exception as e:
                # Record error
                labels = {"error": str(e)}
                if labels_extractor:
                    func_labels = labels_extractor(*args, **kwargs)
                    labels.update(func_labels)

                await GLOBAL_COLLECTOR.record_counter(f"{name}_total", 1.0, {"status": "error", **labels})
                raise

        return wrapper
    return decorator


# Convenience functions
async def record_request_metric(
    llm: str,
    agent: str,
    duration: float,
    tokens: int,
    success: bool,
    cost: float
) -> None:
    """Record LLM request metrics."""
    labels = {"llm": llm, "agent": agent}

    await GLOBAL_COLLECTOR.record_histogram("llm_request_duration_seconds", duration, labels)
    await GLOBAL_COLLECTOR.record_counter("llm_requests_total", 1.0, {**labels, "success": success})
    await GLOBAL_COLLECTOR.record_counter("llm_tokens_total", tokens, {**labels, "type": "total"})
    await GLOBAL_COLLECTOR.record_counter("llm_cost_dollars", cost, labels)


async def record_system_metric(
    metric_name: str,
    value: float,
    labels: Optional[Dict[str, str]] = None
) -> None:
    """Record system metric."""
    await GLOBAL_COLLECTOR.record_gauge(metric_name, value, labels)


async def record_agent_metric(
    agent_name: str,
    metric_name: str,
    value: float
) -> None:
    """Record agent metric."""
    labels = {"agent": agent_name}
    await GLOBAL_COLLECTOR.record_gauge(f"agent_{metric_name}", value, labels)
