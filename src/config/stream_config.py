"""
Stream Configuration - Task 15
Palm Plantation Intelligence System

Configuration for real-time streaming data pipeline including data sources,
processing settings, and delivery mechanisms.
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from enum import Enum
import os


class StreamType(Enum):
    """Stream type enumeration."""
    TBS_PRODUCTION = "tbs_production"
    WEATHER = "weather"
    EQUIPMENT = "equipment"
    QUALITY = "quality"
    ALERTS = "alerts"
    INVENTORY = "inventory"
    MAINTENANCE = "maintenance"


class DataSource(Enum):
    """Data source types."""
    IOT_SENSOR = "iot_sensor"
    PRODUCTION_SYSTEM = "production_system"
    EXTERNAL_API = "external_api"
    MANUAL_INPUT = "manual_input"


@dataclass
class StreamSourceConfig:
    """Configuration for a data stream source."""
    name: str
    source_type: DataSource
    endpoint: str
    update_frequency: int  # seconds
    authentication: Optional[Dict[str, str]]
    metadata: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "source_type": self.source_type.value,
            "endpoint": self.endpoint,
            "update_frequency": self.update_frequency,
            "authentication": self.authentication,
            "metadata": self.metadata
        }


@dataclass
class ProcessingConfig:
    """Stream processing configuration."""
    batch_size: int = 1000
    window_size: int = 60  # seconds
    parallelism: int = 4
    max_latency: int = 5  # seconds
    buffer_size: int = 10000


@dataclass
class AlertConfig:
    """Alert configuration."""
    enabled: bool = True
    channels: List[str]
    severity_thresholds: Dict[str, float]
    cooldowns: Dict[str, int]  # seconds
    escalation_rules: Dict[str, Any]


@dataclass
class StreamConfig:
    """Main stream configuration."""
    # Data sources
    sources: Dict[StreamType, StreamSourceConfig]

    # Processing settings
    processing: ProcessingConfig

    # Alert settings
    alerts: AlertConfig

    # Cache settings
    cache_ttl: Dict[StreamType, int]  # seconds

    # Validation rules
    validation_rules: Dict[StreamType, Dict[str, Any]]

    # WebSocket settings
    websocket: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "sources": {k.value: v.to_dict() for k, v in self.sources.items()},
            "processing": {
                "batch_size": self.processing.batch_size,
                "window_size": self.processing.window_size,
                "parallelism": self.processing.parallelism,
                "max_latency": self.processing.max_latency,
                "buffer_size": self.processing.buffer_size
            },
            "alerts": {
                "enabled": self.alerts.enabled,
                "channels": self.alerts.channels,
                "severity_thresholds": self.alerts.severity_thresholds,
                "cooldowns": self.alerts.cooldowns,
                "escalation_rules": self.alerts.escalation_rules
            },
            "cache_ttl": {k.value: v for k, v in self.cache_ttl.items()},
            "validation_rules": {k.value: v for k, v in self.validation_rules.items()},
            "websocket": self.websocket
        }


def load_stream_config() -> StreamConfig:
    """Load stream configuration from environment and defaults."""
    # Define data sources
    sources = {
        StreamType.TBS_PRODUCTION: StreamSourceConfig(
            name="TBS Scale System",
            source_type=DataSource.PRODUCTION_SYSTEM,
            endpoint=os.getenv("TBS_SCALE_ENDPOINT", "mock://tbs-scale"),
            update_frequency=60,  # 1 minute
            authentication={"type": "api_key", "key": os.getenv("TBS_API_KEY", "")},
            metadata={"location": "mill_a", "device_id": "scale_001"}
        ),
        StreamType.WEATHER: StreamSourceConfig(
            name="Weather Station",
            source_type=DataSource.IOT_SENSOR,
            endpoint=os.getenv("WEATHER_ENDPOINT", "mock://weather-station"),
            update_frequency=300,  # 5 minutes
            authentication=None,
            metadata={"location": "plantation_main", "sensors": ["temp", "humidity", "rainfall", "wind"]}
        ),
        StreamType.EQUIPMENT: StreamSourceConfig(
            name="Equipment Monitor",
            source_type=DataSource.IOT_SENSOR,
            endpoint=os.getenv("EQUIPMENT_ENDPOINT", "mock://equipment-monitor"),
            update_frequency=120,  # 2 minutes
            authentication={"type": "api_key", "key": os.getenv("EQUIPMENT_API_KEY", "")},
            metadata={"devices": ["mill_01", "mill_02", "conveyor_01", "press_01"]}
        ),
        StreamType.QUALITY: StreamSourceConfig(
            name="Quality Control System",
            source_type=DataSource.PRODUCTION_SYSTEM,
            endpoint=os.getenv("QUALITY_ENDPOINT", "mock://quality-system"),
            update_frequency=300,  # 5 minutes
            authentication={"type": "oauth", "token": os.getenv("QUALITY_TOKEN", "")},
            metadata={"parameters": ["moisture", "ffa", "dirt", "color"]}
        ),
        StreamType.ALERTS: StreamSourceConfig(
            name="Alert System",
            source_type=DataSource.PRODUCTION_SYSTEM,
            endpoint=os.getenv("ALERT_ENDPOINT", "mock://alert-system"),
            update_frequency=0,  # Event-driven
            authentication=None,
            metadata={"types": ["equipment", "production", "quality", "safety"]}
        ),
        StreamType.INVENTORY: StreamSourceConfig(
            name="Inventory System",
            source_type=DataSource.PRODUCTION_SYSTEM,
            endpoint=os.getenv("INVENTORY_ENDPOINT", "mock://inventory"),
            update_frequency=600,  # 10 minutes
            authentication={"type": "api_key", "key": os.getenv("INVENTORY_API_KEY", "")},
            metadata={"items": ["cpo", "pk", "chemicals", "spare_parts"]}
        )
    }

    # Processing configuration
    processing = ProcessingConfig(
        batch_size=1000,
        window_size=60,
        parallelism=4,
        max_latency=5,
        buffer_size=10000
    )

    # Alert configuration
    alerts = AlertConfig(
        enabled=True,
        channels=["sms", "email", "dashboard", "whatsapp", "voice"],
        severity_thresholds={
            "critical": 90.0,  # percentile
            "high": 75.0,
            "medium": 50.0,
            "low": 25.0
        },
        cooldowns={
            "critical": 300,  # 5 minutes
            "high": 600,      # 10 minutes
            "medium": 1800,   # 30 minutes
            "low": 3600       # 1 hour
        },
        escalation_rules={
            "immediate": ["critical"],
            "15_min": ["high"],
            "1_hour": ["medium"],
            "4_hours": ["low"]
        }
    )

    # Cache TTL configuration
    cache_ttl = {
        StreamType.TBS_PRODUCTION: 60,   # 1 minute
        StreamType.WEATHER: 300,         # 5 minutes
        StreamType.EQUIPMENT: 120,       # 2 minutes
        StreamType.QUALITY: 300,         # 5 minutes
        StreamType.ALERTS: 3600,         # 1 hour
        StreamType.INVENTORY: 600        # 10 minutes
    }

    # Validation rules
    validation_rules = {
        StreamType.TBS_PRODUCTION: {
            "tbs_receive": {"min": 0, "max": 100000},
            "efficiency": {"min": 0.70, "max": 0.95},
            "timestamp": {"max_age": 300},  # 5 minutes
            "source": {"required": True}
        },
        StreamType.WEATHER: {
            "temperature": {"min": 15, "max": 45},
            "humidity": {"min": 30, "max": 100},
            "rainfall": {"min": 0, "max": 200},
            "wind_speed": {"min": 0, "max": 100},
            "timestamp": {"max_age": 600}  # 10 minutes
        },
        StreamType.EQUIPMENT: {
            "device_id": {"required": True},
            "status": {"values": ["running", "stopped", "maintenance", "error"]},
            "temperature": {"min": 20, "max": 100},
            "vibration": {"min": 0, "max": 50},
            "timestamp": {"max_age": 300}  # 5 minutes
        },
        StreamType.QUALITY: {
            "moisture": {"min": 0, "max": 15},
            "fffa": {"min": 0, "max": 10},
            "dirt": {"min": 0, "max": 5},
            "timestamp": {"max_age": 600}  # 10 minutes
        },
        StreamType.ALERTS: {
            "alert_id": {"required": True},
            "type": {"required": True},
            "severity": {"values": ["critical", "high", "medium", "low"]},
            "timestamp": {"max_age": 86400}  # 1 day
        }
    }

    # WebSocket configuration
    websocket = {
        "enabled": True,
        "port": int(os.getenv("WEBSOCKET_PORT", "8765")),
        "max_connections": 1000,
        "ping_interval": 30,
        "channels": {
            "tbs_live": {"name": "TBS Live Data", "subscribers": 0},
            "weather_live": {"name": "Weather Updates", "subscribers": 0},
            "alerts_live": {"name": "Live Alerts", "subscribers": 0},
            "equipment_live": {"name": "Equipment Status", "subscribers": 0},
            "dashboard_updates": {"name": "Dashboard Updates", "subscribers": 0}
        }
    }

    return StreamConfig(
        sources=sources,
        processing=processing,
        alerts=alerts,
        cache_ttl=cache_ttl,
        validation_rules=validation_rules,
        websocket=websocket
    )


# Default configuration instance
DEFAULT_CONFIG = load_stream_config()

# Streaming architecture definition
STREAMING_ARCHITECTURE = {
    "data_sources": {
        "iot_sensors": ["tbs_scales", "weather_stations", "equipment_monitors"],
        "production_systems": ["mill_control", "quality_check", "inventory"],
        "external_apis": ["weather_forecast", "market_prices", "satellite_imagery"],
        "manual_inputs": ["field_reports", "quality_inspections", "maintenance_logs"]
    },
    "stream_processing": {
        "ingestion": "Apache Kafka (high throughput)",
        "processing": "Apache Flink (low latency)",
        "storage": "TimescaleDB (time-series)",
        "caching": "Redis (fast access)"
    },
    "agent_consumption": {
        "real_time_alerts": "WebSocket push",
        "dashboard_updates": "Server-Sent Events",
        "query_responses": "Direct API"
    },
    "latency_targets": {
        "data_ingestion": "<1 second",
        "stream_processing": "<2 seconds",
        "agent_consumption": "<1 second",
        "total_pipeline": "<5 seconds"
    },
    "throughput_targets": {
        "messages_per_second": 10000,
        "concurrent_streams": 100,
        "active_connections": 1000
    }
}

# Example streaming data templates
STREAM_DATA_EXAMPLES = {
    "tbs_production": {
        "timestamp": "2025-11-04T10:30:15Z",
        "source": "mill_a",
        "tbs_receive": 1250.5,
        "ffb_process": 1087.3,
        "efficiency": 0.869,
        "anomaly_score": 0.12,
        "location": {"mill": "A", "line": 1}
    },
    "weather": {
        "timestamp": "2025-11-04T10:35:00Z",
        "location": "plantation_main",
        "temperature": 28.5,
        "humidity": 78,
        "rainfall": 0.0,
        "wind_speed": 12.3,
        "conditions": "partly_cloudy"
    },
    "equipment": {
        "timestamp": "2025-11-04T10:32:00Z",
        "device_id": "mill_01",
        "status": "running",
        "temperature": 45.2,
        "vibration": 3.1,
        "rpm": 1450,
        "pressure": 8.5
    },
    "quality": {
        "timestamp": "2025-11-04T10:30:00Z",
        "sample_id": "QC_20251104_001",
        "moisture": 8.5,
        "fffa": 3.2,
        "dirt": 1.1,
        "color": "yellow",
        "grade": "A"
    },
    "alert": {
        "timestamp": "2025-11-04T10:33:00Z",
        "alert_id": "ALT_20251104_001",
        "type": "equipment",
        "severity": "high",
        "message": "Mill 01 temperature above threshold",
        "source": "mill_01",
        "value": 45.2,
        "threshold": 45.0,
        "acknowledged": False
    }
}
