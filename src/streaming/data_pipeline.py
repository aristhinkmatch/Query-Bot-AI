"""
Data Pipeline - Task 15
Palm Plantation Intelligence System

Main orchestrator for real-time streaming data pipeline, coordinating data ingestion,
processing, validation, and delivery to agents and dashboards.
"""

import asyncio
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, AsyncIterator
from dataclasses import dataclass, asdict
from enum import Enum

from config.stream_config import DEFAULT_CONFIG, StreamConfig, StreamType, STREAM_DATA_EXAMPLES
from services.data_validation import DataValidator, ValidationResult
from services.alert_processor import AlertProcessor, Alert, AlertSeverity, AlertType
from streaming.event_bus import EventBus, Event, EventType, EventPriority
from streaming.stream_processors import StreamProcessorManager, ProcessedData


class PipelineStatus(Enum):
    """Pipeline status."""
    INITIALIZING = "initializing"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPING = "stopping"
    STOPPED = "stopped"
    ERROR = "error"


@dataclass
class PipelineMetrics:
    """Pipeline performance metrics."""
    status: PipelineStatus
    messages_per_second: float
    avg_latency_ms: float
    throughput_mbps: float
    error_rate: float
    active_sources: int
    messages_processed: int
    alerts_generated: int

    def to_dict(self) -> Dict[str, Any]:
        result = asdict(self)
        result['status'] = self.status.value
        return result


@dataclass
class DataSourceSimulator:
    """Simulator for data sources."""
    source_type: StreamType
    endpoint: str
    update_frequency: int
    active: bool = False

    async def stream_data(self) -> AsyncIterator[Dict[str, Any]]:
        """Simulate data streaming."""
        counter = 0
        while self.active:
            counter += 1

            # Generate sample data based on stream type
            if self.source_type == StreamType.TBS_PRODUCTION:
                data = {
                    "timestamp": datetime.now().isoformat(),
                    "source": "mill_a",
                    "tbs_receive": 1200 + (counter % 200),
                    "ffb_process": 1050 + (counter % 180),
                    "efficiency": 0.85 + (counter % 50) / 1000,
                    "location": {"mill": "A", "line": 1}
                }
            elif self.source_type == StreamType.WEATHER:
                data = {
                    "timestamp": datetime.now().isoformat(),
                    "location": "plantation_main",
                    "temperature": 27 + (counter % 100) / 10,
                    "humidity": 75 + (counter % 50) / 10,
                    "rainfall": max(0, (counter % 30) - 25),
                    "wind_speed": 10 + (counter % 20) / 5,
                    "conditions": "partly_cloudy"
                }
            elif self.source_type == StreamType.EQUIPMENT:
                data = {
                    "timestamp": datetime.now().isoformat(),
                    "device_id": f"mill_{counter % 3 + 1:01d}",
                    "status": "running" if counter % 10 < 9 else "error",
                    "temperature": 45 + (counter % 100) / 10,
                    "vibration": 2 + (counter % 50) / 10,
                    "rpm": 1450 + (counter % 100),
                    "pressure": 8 + (counter % 40) / 10
                }
            elif self.source_type == StreamType.QUALITY:
                data = {
                    "timestamp": datetime.now().isoformat(),
                    "sample_id": f"QC_{datetime.now().strftime('%Y%m%d')}_{counter:03d}",
                    "moisture": 8 + (counter % 50) / 10,
                    "fffa": 3 + (counter % 30) / 10,
                    "dirt": 1 + (counter % 20) / 10,
                    "color": "yellow",
                    "grade": "A"
                }
            else:
                data = {
                    "timestamp": datetime.now().isoformat(),
                    "source": self.source_type.value,
                    "value": counter,
                    "status": "normal"
                }

            yield data

            # Wait for next update
            await asyncio.sleep(self.update_frequency)


class DataPipeline:
    """
    Real-time streaming data pipeline orchestrator.

    Features:
    - Multi-source data ingestion
    - Stream processing and validation
    - Event-driven architecture
    - Alert generation
    - Real-time metrics
    - Scalable processing
    """

    def __init__(self, config: Optional[StreamConfig] = None):
        """
        Initialize data pipeline.

        Args:
            config: Stream configuration
        """
        self.config = config or DEFAULT_CONFIG
        self.status = PipelineStatus.INITIALIZING
        self.start_time = None

        # Initialize components
        self.validator = DataValidator()
        self.alert_processor = AlertProcessor()
        self.event_bus = EventBus()
        self.processor_manager = StreamProcessorManager()

        # Data sources
        self.data_sources: Dict[StreamType, DataSourceSimulator] = {}
        self._initialize_data_sources()

        # Metrics
        self.metrics = {
            "messages_processed": 0,
            "messages_failed": 0,
            "total_latency_ms": 0.0,
            "alerts_generated": 0,
            "last_update": None
        }

        # Event handlers
        self._setup_event_handlers()

    def _initialize_data_sources(self) -> None:
        """Initialize data source simulators."""
        for stream_type, source_config in self.config.sources.items():
            simulator = DataSourceSimulator(
                source_type=stream_type,
                endpoint=source_config.endpoint,
                update_frequency=source_config.update_frequency,
                active=False
            )
            self.data_sources[stream_type] = simulator

    def _setup_event_handlers(self) -> None:
        """Setup event bus handlers."""
        # Handle TBS production events
        self.event_bus.subscribe(
            EventType.TBS_PRODUCTION,
            self._handle_tbs_event
        )

        # Handle weather events
        self.event_bus.subscribe(
            EventType.WEATHER_UPDATE,
            self._handle_weather_event
        )

        # Handle equipment events
        self.event_bus.subscribe(
            EventType.EQUIPMENT_STATUS,
            self._handle_equipment_event
        )

        # Handle quality events
        self.event_bus.subscribe(
            EventType.QUALITY_CHECK,
            self._handle_quality_event
        )

        # Handle alerts
        self.event_bus.subscribe(
            EventType.ALERT_TRIGGERED,
            self._handle_alert_event
        )

    async def start(self) -> Dict[str, Any]:
        """
        Start the data pipeline.

        Returns:
            Startup status
        """
        self.status = PipelineStatus.RUNNING
        self.start_time = datetime.now()

        # Activate data sources
        for source in self.data_sources.values():
            source.active = True

        return {
            "status": "started",
            "timestamp": datetime.now().isoformat(),
            "active_sources": len(self.data_sources),
            "config": self.config.to_dict()
        }

    async def stop(self) -> Dict[str, Any]:
        """
        Stop the data pipeline.

        Returns:
            Shutdown status
        """
        self.status = PipelineStatus.STOPPING

        # Deactivate data sources
        for source in self.data_sources.values():
            source.active = False

        self.status = PipelineStatus.STOPPED

        return {
            "status": "stopped",
            "timestamp": datetime.now().isoformat(),
            "uptime_seconds": (datetime.now() - self.start_time).total_seconds() if self.start_time else 0
        }

    async def ingest_data(
        self,
        stream_type: StreamType,
        data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Ingest data into the pipeline.

        Args:
            stream_type: Type of data stream
            data: Data to ingest

        Returns:
            Ingestion result
        """
        start_time = time.time()

        try:
            # 1. Validate data
            validation_rules = self.config.validation_rules.get(stream_type, {})
            validation_result = await self.validator.validate_data(
                data, stream_type.value, validation_rules
            )

            if not validation_result.valid:
                # Publish validation failure event
                await self.event_bus.publish(Event(
                    event_id=f"val_{int(time.time() * 1000)}",
                    event_type=EventType.DATA_VALIDATION_FAILED,
                    data={
                        "validation_result": validation_result.to_dict(),
                        "original_data": data
                    },
                    timestamp=datetime.now(),
                    source="pipeline_validator",
                    priority=EventPriority.HIGH
                ))

                self.metrics["messages_failed"] += 1

                return {
                    "status": "validation_failed",
                    "violations": [v.to_dict() for v in validation_result.violations],
                    "processing_time_ms": (time.time() - start_time) * 1000
                }

            # 2. Process data
            processed_data = await self.processor_manager.process_data(
                stream_type.value,
                validation_result.data
            )

            if not processed_data:
                self.metrics["messages_failed"] += 1
                return {
                    "status": "processing_failed",
                    "error": "No processor available",
                    "processing_time_ms": (time.time() - start_time) * 1000
                }

            # 3. Publish event
            event_type = self._get_event_type_for_stream(stream_type)
            event = Event(
                event_id=f"evt_{int(time.time() * 1000)}",
                event_type=event_type,
                data=processed_data.to_dict(),
                timestamp=datetime.now(),
                source=f"pipeline_{stream_type.value}",
                priority=EventPriority.NORMAL
            )

            publish_result = await self.event_bus.publish(event)

            # 4. Check for anomalies and generate alerts
            if processed_data.anomalies:
                alert_result = await self._process_anomalies(
                    stream_type,
                    processed_data.anomalies
                )
                self.metrics["alerts_generated"] += alert_result.get("alerts_sent", 0)

            # Update metrics
            latency = (time.time() - start_time) * 1000
            self.metrics["messages_processed"] += 1
            self.metrics["total_latency_ms"] += latency
            self.metrics["last_update"] = datetime.now()

            return {
                "status": "success",
                "event_id": event.event_id,
                "processing_time_ms": round(latency, 2),
                "processed_data": processed_data.to_dict(),
                "event_published": publish_result.get("subscribers_notified", 0)
            }

        except Exception as e:
            self.metrics["messages_failed"] += 1
            return {
                "status": "error",
                "error": str(e),
                "processing_time_ms": (time.time() - start_time) * 1000
            }

    def _get_event_type_for_stream(self, stream_type: StreamType) -> EventType:
        """Get event type for stream type."""
        type_map = {
            StreamType.TBS_PRODUCTION: EventType.TBS_PRODUCTION,
            StreamType.WEATHER: EventType.WEATHER_UPDATE,
            StreamType.EQUIPMENT: EventType.EQUIPMENT_STATUS,
            StreamType.QUALITY: EventType.QUALITY_CHECK,
            StreamType.ALERTS: EventType.ALERT_TRIGGERED,
            StreamType.INVENTORY: EventType.INVENTORY_UPDATE
        }
        return type_map.get(stream_type, EventType.SYSTEM_METRIC)

    async def _process_anomalies(
        self,
        stream_type: StreamType,
        anomalies: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Process detected anomalies and generate alerts."""
        alerts_sent = 0

        for anomaly in anomalies:
            severity_map = {
                "critical": AlertSeverity.CRITICAL,
                "high": AlertSeverity.HIGH,
                "medium": AlertSeverity.MEDIUM,
                "low": AlertSeverity.LOW
            }

            severity = severity_map.get(
                anomaly.get("severity", "medium"),
                AlertSeverity.MEDIUM
            )

            alert = Alert(
                alert_id=f"ALT_{int(time.time() * 1000)}",
                type=AlertType.PRODUCTION,
                severity=severity,
                title=f"Anomaly detected in {stream_type.value}",
                message=anomaly.get("message", "Unknown anomaly"),
                source=stream_type.value,
                data=anomaly,
                timestamp=datetime.now()
            )

            result = await self.alert_processor.process_alert(alert)
            if result.get("status") == "processed":
                alerts_sent += 1

        return {"alerts_sent": alerts_sent}

    async def _handle_tbs_event(self, event: Event) -> None:
        """Handle TBS production events."""
        # TBS-specific event handling
        processed_data = event.data.get("processed_data", {})
        efficiency = processed_data.get("processed_data", {}).get("efficiency", 0)

        # Check for efficiency alerts
        if efficiency < 0.80:
            await self.event_bus.publish(Event(
                event_id=f"eff_{int(time.time() * 1000)}",
                event_type=EventType.ALERT_TRIGGERED,
                data={
                    "type": "low_efficiency",
                    "value": efficiency,
                    "threshold": 0.80
                },
                timestamp=datetime.now(),
                source="tbs_monitor",
                priority=EventPriority.HIGH
            ))

    async def _handle_weather_event(self, event: Event) -> None:
        """Handle weather events."""
        processed_data = event.data.get("processed_data", {})
        weather_data = processed_data.get("processed_data", {})

        # Check for extreme weather
        temp = weather_data.get("temperature", 0)
        rainfall = weather_data.get("rainfall", 0)

        if temp > 40 or rainfall > 100:
            await self.event_bus.publish(Event(
                event_id=f"wx_{int(time.time() * 1000)}",
                event_type=EventType.ALERT_TRIGGERED,
                data={
                    "type": "extreme_weather",
                    "temperature": temp,
                    "rainfall": rainfall
                },
                timestamp=datetime.now(),
                source="weather_monitor",
                priority=EventPriority.HIGH
            ))

    async def _handle_equipment_event(self, event: Event) -> None:
        """Handle equipment events."""
        processed_data = event.data.get("processed_data", {})
        equipment_data = processed_data.get("processed_data", {})

        # Check for equipment issues
        status = equipment_data.get("status_category", "")
        if status == "error":
            await self.event_bus.publish(Event(
                event_id=f"eq_{int(time.time() * 1000)}",
                event_type=EventType.ALERT_TRIGGERED,
                data={
                    "type": "equipment_error",
                    "device_id": equipment_data.get("device_id"),
                    "status": equipment_data.get("status")
                },
                timestamp=datetime.now(),
                source="equipment_monitor",
                priority=EventPriority.CRITICAL
            ))

    async def _handle_quality_event(self, event: Event) -> None:
        """Handle quality check events."""
        processed_data = event.data.get("processed_data", {})
        quality_data = processed_data.get("processed_data", {})

        # Check for quality issues
        moisture = quality_data.get("moisture", 0)
        fffa = quality_data.get("fffa", 0)

        if moisture > 10 or fffa > 5:
            await self.event_bus.publish(Event(
                event_id=f"qc_{int(time.time() * 1000)}",
                event_type=EventType.ALERT_TRIGGERED,
                data={
                    "type": "quality_issue",
                    "moisture": moisture,
                    "fffa": fffa,
                    "sample_id": quality_data.get("sample_id")
                },
                timestamp=datetime.now(),
                source="quality_monitor",
                priority=EventPriority.HIGH
            ))

    async def _handle_alert_event(self, event: Event) -> None:
        """Handle alert events."""
        # Alert-specific event handling
        pass

    async def stream_data_from_sources(self) -> None:
        """Start streaming data from all configured sources."""
        tasks = []
        for stream_type, source in self.data_sources.items():
            if source.update_frequency > 0:  # Only stream periodic sources
                task = asyncio.create_task(self._stream_from_source(source))
                tasks.append(task)

        if tasks:
            await asyncio.gather(*tasks)

    async def _stream_from_source(self, source: DataSourceSimulator) -> None:
        """Stream data from a single source."""
        async for data in source.stream_data():
            await self.ingest_data(source.source_type, data)

    async def get_pipeline_metrics(self) -> Dict[str, Any]:
        """Get pipeline performance metrics."""
        # Calculate derived metrics
        now = datetime.now()
        uptime_seconds = (now - self.start_time).total_seconds() if self.start_time else 0

        avg_latency = (
            self.metrics["total_latency_ms"] / self.metrics["messages_processed"]
            if self.metrics["messages_processed"] > 0 else 0
        )

        messages_per_second = (
            self.metrics["messages_processed"] / uptime_seconds
            if uptime_seconds > 0 else 0
        )

        error_rate = (
            self.metrics["messages_failed"] /
            max(1, self.metrics["messages_processed"] + self.metrics["messages_failed"])
        )

        return {
            "status": "success",
            "metrics": PipelineMetrics(
                status=self.status,
                messages_per_second=round(messages_per_second, 2),
                avg_latency_ms=round(avg_latency, 2),
                throughput_mbps=round(messages_per_second * 0.001, 2),  # Approximate
                error_rate=round(error_rate, 4),
                active_sources=len([s for s in self.data_sources.values() if s.active]),
                messages_processed=self.metrics["messages_processed"],
                alerts_generated=self.metrics["alerts_generated"]
            ).to_dict(),
            "component_status": {
                "validator": self.validator.get_validation_statistics(),
                "alert_processor": await self.alert_processor.get_alert_statistics(),
                "event_bus": self.event_bus.get_event_bus_statistics(),
                "processors": self.processor_manager.get_all_statistics()
            },
            "uptime_seconds": uptime_seconds
        }

    async def get_current_data(self) -> Dict[str, Any]:
        """Get current (latest) data from all streams."""
        # Get latest events from event bus
        tbs_events = self.event_bus.get_event_history(EventType.TBS_PRODUCTION, limit=1)
        weather_events = self.event_bus.get_event_history(EventType.WEATHER_UPDATE, limit=1)
        equipment_events = self.event_bus.get_event_history(EventType.EQUIPMENT_STATUS, limit=5)
        quality_events = self.event_bus.get_event_history(EventType.QUALITY_CHECK, limit=1)

        return {
            "status": "success",
            "timestamp": datetime.now().isoformat(),
            "current_data": {
                "tbs_production": tbs_events[0] if tbs_events else None,
                "weather": weather_events[0] if weather_events else None,
                "equipment": equipment_events,
                "quality": quality_events[0] if quality_events else None
            }
        }

    async def reset_metrics(self) -> None:
        """Reset all pipeline metrics."""
        self.metrics = {
            "messages_processed": 0,
            "messages_failed": 0,
            "total_latency_ms": 0.0,
            "alerts_generated": 0,
            "last_update": None
        }
        self.validator.clear_statistics()
        await self.alert_processor.clear_history()
        self.event_bus.clear_history()
