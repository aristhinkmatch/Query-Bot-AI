"""
Monitoring Configuration - Task 16
Palm Plantation Intelligence System

Configuration for system monitoring and observability including metrics,
thresholds, SLAs, and alerting rules.
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from enum import Enum
import os


class MetricType(Enum):
    """Metric types."""
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    SUMMARY = "summary"


class AlertSeverity(Enum):
    """Alert severity levels."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class MetricCategory(Enum):
    """Metric categories."""
    PERFORMANCE = "performance"
    COST = "cost"
    RELIABILITY = "reliability"
    BUSINESS = "business"


@dataclass
class SLADefinition:
    """SLA definition."""
    name: str
    metric: str
    threshold: float
    operator: str  # <, >, <=, >=
    window: str  # 1m, 5m, 1h, 1d
    description: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class AlertRule:
    """Alert rule definition."""
    name: str
    severity: AlertSeverity
    condition: str
    threshold: float
    window: str
    category: MetricCategory
    enabled: bool = True
    cooldown: int = 300  # seconds
    message: str = ""
    actions: List[str] = None

    def __post_init__(self):
        if self.actions is None:
            self.actions = []

    def to_dict(self) -> Dict[str, Any]:
        result = asdict(self)
        result['severity'] = self.severity.value
        result['category'] = self.category.value
        return result


@dataclass
class MonitoringConfig:
    """Main monitoring configuration."""
    # Collection settings
    collection_interval: int  # seconds
    retention_period: int  # days
    max_metrics: int

    # SLA definitions
    slas: List[SLADefinition]

    # Alert rules
    alert_rules: List[AlertRule]

    # Dashboard settings
    refresh_interval: int  # seconds
    real_time_enabled: bool

    # Integration settings
    prometheus_enabled: bool
    grafana_enabled: bool
    slack_enabled: bool
    email_enabled: bool

    def to_dict(self) -> Dict[str, Any]:
        return {
            "collection_interval": self.collection_interval,
            "retention_period": self.retention_period,
            "max_metrics": self.max_metrics,
            "slas": [sla.to_dict() for sla in self.slas],
            "alert_rules": [rule.to_dict() for rule in self.alert_rules],
            "refresh_interval": self.refresh_interval,
            "real_time_enabled": self.real_time_enabled,
            "integrations": {
                "prometheus": self.prometheus_enabled,
                "grafana": self.grafana_enabled,
                "slack": self.slack_enabled,
                "email": self.email_enabled
            }
        }


def load_monitoring_config() -> MonitoringConfig:
    """Load monitoring configuration."""
    # SLA definitions
    slas = [
        SLADefinition(
            name="query_response_time",
            metric="llm_request_duration_seconds",
            threshold=3.0,
            operator="<=",
            window="5m",
            description="95% of queries must respond within 3 seconds"
        ),
        SLADefinition(
            name="system_availability",
            metric="system_availability_percentage",
            threshold=99.5,
            operator=">=",
            window="1h",
            description="System availability must be at least 99.5%"
        ),
        SLADefinition(
            name="error_rate",
            metric="error_rate_percentage",
            threshold=1.0,
            operator="<=",
            window="5m",
            description="Error rate must be below 1%"
        ),
        SLADefinition(
            name="data_freshness",
            metric="data_freshness_seconds",
            threshold=30,
            operator="<=",
            window="1m",
            description="Data must be fresh within 30 seconds"
        ),
        SLADefinition(
            name="daily_budget",
            metric="daily_cost_dollars",
            threshold=200.0,
            operator="<=",
            window="1d",
            description="Daily cost must not exceed budget"
        )
    ]

    # Alert rules
    alert_rules = [
        AlertRule(
            name="high_latency",
            severity=AlertSeverity.HIGH,
            condition="llm_request_duration_seconds",
            threshold=5.0,
            window="5m",
            category=MetricCategory.PERFORMANCE,
            message="High latency detected: {value}s > {threshold}s",
            actions=["slack", "email"]
        ),
        AlertRule(
            name="critical_latency",
            severity=AlertSeverity.CRITICAL,
            condition="llm_request_duration_seconds",
            threshold=10.0,
            window="2m",
            category=MetricCategory.PERFORMANCE,
            message="Critical latency detected: {value}s > {threshold}s",
            actions=["slack", "email", "pagerduty"]
        ),
        AlertRule(
            name="high_error_rate",
            severity=AlertSeverity.CRITICAL,
            condition="error_rate_percentage",
            threshold=5.0,
            window="5m",
            category=MetricCategory.RELIABILITY,
            message="High error rate: {value}% > {threshold}%",
            actions=["slack", "email", "pagerduty"]
        ),
        AlertRule(
            name="low_success_rate",
            severity=AlertSeverity.HIGH,
            condition="success_rate_percentage",
            threshold=95.0,
            window="5m",
            category=MetricCategory.RELIABILITY,
            message="Low success rate: {value}% < {threshold}%",
            actions=["slack", "email"]
        ),
        AlertRule(
            name="cost_spike",
            severity=AlertSeverity.HIGH,
            condition="cost_per_hour_dollars",
            threshold=20.0,
            window="1h",
            category=MetricCategory.COST,
            message="Cost spike detected: ${value}/hour > ${threshold}/hour",
            actions=["slack", "email"]
        ),
        AlertRule(
            name="budget_exceeded",
            severity=AlertSeverity.CRITICAL,
            condition="daily_cost_dollars",
            threshold=200.0,
            window="1d",
            category=MetricCategory.COST,
            message="Daily budget exceeded: ${value} > ${threshold}",
            actions=["slack", "email", "pagerduty"]
        ),
        AlertRule(
            name="low_throughput",
            severity=AlertSeverity.MEDIUM,
            condition="requests_per_minute",
            threshold=10.0,
            window="10m",
            category=MetricCategory.PERFORMANCE,
            message="Low throughput: {value} rpm < {threshold} rpm",
            actions=["slack"]
        ),
        AlertRule(
            name="llm_unavailable",
            severity=AlertSeverity.CRITICAL,
            condition="llm_availability_percentage",
            threshold=90.0,
            window="2m",
            category=MetricCategory.RELIABILITY,
            message="LLM availability low: {value}% < {threshold}%",
            actions=["slack", "email", "pagerduty"]
        ),
        AlertRule(
            name="anomalous_token_usage",
            severity=AlertSeverity.MEDIUM,
            condition="tokens_per_request",
            threshold=5000.0,
            window="5m",
            category=MetricCategory.PERFORMANCE,
            message="Anomalous token usage: {value} tokens > {threshold} tokens",
            actions=["slack"]
        ),
        AlertRule(
            name="quality_score_drop",
            severity=AlertSeverity.MEDIUM,
            condition="quality_score",
            threshold=80.0,
            window="15m",
            category=MetricCategory.BUSINESS,
            message="Quality score dropped: {value} < {threshold}",
            actions=["slack", "email"]
        )
    ]

    return MonitoringConfig(
        collection_interval=10,  # 10 seconds
        retention_period=90,  # 90 days
        max_metrics=10000,
        slas=slas,
        alert_rules=alert_rules,
        refresh_interval=5,  # 5 seconds
        real_time_enabled=True,
        prometheus_enabled=os.getenv("PROMETHEUS_ENABLED", "false").lower() == "true",
        grafana_enabled=os.getenv("GRAFANA_ENABLED", "false").lower() == "true",
        slack_enabled=os.getenv("SLACK_ENABLED", "false").lower() == "true",
        email_enabled=os.getenv("EMAIL_ENABLED", "true").lower() == "true"
    )


# Default configuration instance
DEFAULT_CONFIG = load_monitoring_config()

# LLM pricing configuration
LLM_PRICING = {
    "gpt_oss_20b": {"input": 0.0001, "output": 0.0001, "currency": "USD"},
    "qwen3_32b": {"input": 0.0002, "output": 0.0002, "currency": "USD"},
    "qwen3_235b": {"input": 0.001, "output": 0.001, "currency": "USD"},
    "nemotron": {"input": 0.0005, "output": 0.0005, "currency": "USD"},
    "llama4": {"input": 0.002, "output": 0.002, "currency": "USD"},
    "gemini_flash": {"input": 0.0001, "output": 0.0001, "currency": "USD"}
}

# Metric definitions
METRIC_DEFINITIONS = {
    # LLM metrics
    "llm_requests_total": {
        "type": MetricType.COUNTER,
        "description": "Total number of LLM requests",
        "labels": ["llm", "agent", "query_type", "success"]
    },
    "llm_request_duration_seconds": {
        "type": MetricType.HISTOGRAM,
        "description": "Request duration in seconds",
        "labels": ["llm", "agent"]
    },
    "llm_tokens_total": {
        "type": MetricType.COUNTER,
        "description": "Total tokens used",
        "labels": ["llm", "agent", "type"]
    },
    "llm_cost_dollars": {
        "type": MetricType.COUNTER,
        "description": "Total cost in dollars",
        "labels": ["llm", "agent"]
    },
    "llm_availability_percentage": {
        "type": MetricType.GAUGE,
        "description": "LLM availability percentage",
        "labels": ["llm"]
    },

    # System metrics
    "system_availability_percentage": {
        "type": MetricType.GAUGE,
        "description": "Overall system availability",
        "labels": []
    },
    "error_rate_percentage": {
        "type": MetricType.GAUGE,
        "description": "Error rate percentage",
        "labels": []
    },
    "success_rate_percentage": {
        "type": MetricType.GAUGE,
        "description": "Success rate percentage",
        "labels": []
    },
    "requests_per_minute": {
        "type": MetricType.GAUGE,
        "description": "Requests per minute",
        "labels": []
    },
    "data_freshness_seconds": {
        "type": MetricType.GAUGE,
        "description": "Data freshness in seconds",
        "labels": ["stream_type"]
    },

    # Cost metrics
    "daily_cost_dollars": {
        "type": MetricType.GAUGE,
        "description": "Daily cost in dollars",
        "labels": []
    },
    "cost_per_hour_dollars": {
        "type": MetricType.GAUGE,
        "description": "Cost per hour",
        "labels": []
    },
    "monthly_cost_dollars": {
        "type": MetricType.GAUGE,
        "description": "Monthly cost projection",
        "labels": []
    },

    # Agent metrics
    "agent_requests_total": {
        "type": MetricType.COUNTER,
        "description": "Total agent requests",
        "labels": ["agent", "query_type"]
    },
    "agent_response_time_seconds": {
        "type": MetricType.HISTOGRAM,
        "description": "Agent response time",
        "labels": ["agent"]
    },

    # Business metrics
    "quality_score": {
        "type": MetricType.GAUGE,
        "description": "Quality score",
        "labels": ["category"]
    },
    "user_satisfaction": {
        "type": MetricType.GAUGE,
        "description": "User satisfaction score",
        "labels": ["agent"]
    },
    "tokens_per_request": {
        "type": MetricType.HISTOGRAM,
        "description": "Tokens per request",
        "labels": ["llm"]
    }
}

# Dashboard layout configuration
DASHBOARD_LAYOUT = {
    "executive": {
        "title": "Executive Dashboard",
        "refresh_interval": 30,
        "widgets": [
            {"type": "metric", "title": "System Status", "metric": "system_availability_percentage"},
            {"type": "metric", "title": "Daily Cost", "metric": "daily_cost_dollars"},
            {"type": "chart", "title": "Performance Trend", "metrics": ["llm_request_duration_seconds"]},
            {"type": "table", "title": "Top Alerts", "source": "alerts"}
        ]
    },
    "operations": {
        "title": "Operations Dashboard",
        "refresh_interval": 10,
        "widgets": [
            {"type": "chart", "title": "Request Rate", "metrics": ["requests_per_minute"]},
            {"type": "chart", "title": "Latency Distribution", "metrics": ["llm_request_duration_seconds"]},
            {"type": "table", "title": "LLM Performance", "source": "llm_metrics"},
            {"type": "chart", "title": "Error Rate", "metrics": ["error_rate_percentage"]},
            {"type": "table", "title": "Active Alerts", "source": "alerts"}
        ]
    },
    "cost": {
        "title": "Cost Analysis Dashboard",
        "refresh_interval": 60,
        "widgets": [
            {"type": "metric", "title": "Daily Cost", "metric": "daily_cost_dollars"},
            {"type": "metric", "title": "Monthly Projection", "metric": "monthly_cost_dollars"},
            {"type": "chart", "title": "Cost by LLM", "metrics": ["llm_cost_dollars"]},
            {"type": "chart", "title": "Cost Trend", "metrics": ["daily_cost_dollars"]}
        ]
    }
}

# Executive reporting configuration
EXECUTIVE_REPORT = {
    "daily_summary": {
        "enabled": True,
        "time": "09:00",
        "recipients": ["executives@plantation.com"],
        "sections": [
            "system_overview",
            "performance_summary",
            "cost_analysis",
            "key_alerts",
            "recommendations"
        ]
    },
    "weekly_summary": {
        "enabled": True,
        "day": "monday",
        "time": "09:00",
        "recipients": ["management@plantation.com"],
        "sections": [
            "weekly_trends",
            "cost_optimization",
            "performance_analysis",
            "sla_compliance"
        ]
    }
}

# Monitoring targets
MONITORING_TARGETS = {
    "latency": {
        "p50": 1.0,  # seconds
        "p95": 3.0,
        "p99": 5.0
    },
    "availability": {
        "system": 99.5,  # percentage
        "llm_api": 99.0
    },
    "cost": {
        "daily_budget": 200.0,  # USD
        "monthly_budget": 6000.0
    },
    "quality": {
        "min_score": 80.0,
        "target_score": 90.0
    }
}
