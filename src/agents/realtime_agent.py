"""
Real-Time Agent - Task 15
Palm Plantation Intelligence System

Main conversational interface for real-time streaming data pipeline,
providing live insights, alerts, and monitoring capabilities.
"""

import asyncio
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from sqlalchemy.orm import Session

from streaming.data_pipeline import DataPipeline, PipelineMetrics, StreamType
from streaming.event_bus import Event, EventType
from services.alert_processor import AlertProcessor, Alert, AlertSeverity, AlertType
from services.data_validation import DataValidator
from config.stream_config import DEFAULT_CONFIG


class RealTimeQuery:
    """Real-time query request."""
    def __init__(
        self,
        query_type: str,
        parameters: Dict[str, Any],
        response_format: str = "summary"
    ):
        self.query_type = query_type
        self.parameters = parameters
        self.response_format = response_format
        self.timestamp = datetime.now()


class RealTimeResponse:
    """Real-time query response."""
    def __init__(
        self,
        query_type: str,
        data: Dict[str, Any],
        insights: List[str],
        alerts: List[Dict[str, Any]],
        timestamp: datetime,
        processing_time_ms: float
    ):
        self.query_type = query_type
        self.data = data
        self.insights = insights
        self.alerts = alerts
        self.timestamp = timestamp
        self.processing_time_ms = processing_time_ms

    def to_dict(self) -> Dict[str, Any]:
        return {
            "query_type": self.query_type,
            "data": self.data,
            "insights": self.insights,
            "alerts": self.alerts,
            "timestamp": self.timestamp.isoformat(),
            "processing_time_ms": self.processing_time_ms
        }


class RealTimeAgent:
    """
    Real-time data monitoring and analysis agent.

    Features:
    - Live data queries
    - Real-time alerts and notifications
    - Anomaly detection and analysis
    - Streaming data insights
    - Performance monitoring
    """

    def __init__(self, db: Optional[Session] = None):
        """
        Initialize real-time agent.

        Args:
            db: Optional database session
        """
        self.db = db
        self.pipeline = DataPipeline(DEFAULT_CONFIG)
        self.alert_processor = AlertProcessor()
        self.validator = DataValidator()

        # Statistics
        self.stats = {
            "total_queries": 0,
            "queries_by_type": {},
            "avg_response_time_ms": 0.0,
            "alerts_processed": 0,
            "anomalies_detected": 0
        }

        # Event subscriptions
        self._setup_subscriptions()

    def _setup_subscriptions(self) -> None:
        """Setup event subscriptions for real-time monitoring."""
        # Subscribe to all event types
        for event_type in EventType:
            self.pipeline.event_bus.subscribe(
                event_type,
                self._handle_event
            )

    async def _handle_event(self, event: Event) -> None:
        """Handle incoming events."""
        # Process events for real-time analysis
        if event.event_type == EventType.ALERT_TRIGGERED:
            self.stats["alerts_processed"] += 1
        elif event.event_type in [
            EventType.TBS_PRODUCTION,
            EventType.WEATHER_UPDATE,
            EventType.EQUIPMENT_STATUS,
            EventType.QUALITY_CHECK
        ]:
            # Check for anomalies in event data
            processed_data = event.data.get("processed_data", {})
            anomalies = processed_data.get("anomalies", [])
            if anomalies:
                self.stats["anomalies_detected"] += len(anomalies)

    async def query_live_data(
        self,
        query: RealTimeQuery
    ) -> RealTimeResponse:
        """
        Query live data from the pipeline.

        Args:
            query: Real-time query request

        Returns:
            RealTimeResponse with data and insights
        """
        start_time = time.time()

        try:
            query_type = query.query_type
            parameters = query.parameters

            # Route query based on type
            if query_type == "tbs_status":
                result = await self._query_tbs_status(parameters)
            elif query_type == "weather_impact":
                result = await self._query_weather_impact(parameters)
            elif query_type == "equipment_health":
                result = await self._query_equipment_health(parameters)
            elif query_type == "quality_metrics":
                result = await self._query_quality_metrics(parameters)
            elif query_type == "production_overview":
                result = await self._query_production_overview(parameters)
            elif query_type == "active_alerts":
                result = await self._query_active_alerts(parameters)
            elif query_type == "pipeline_health":
                result = await self._query_pipeline_health(parameters)
            else:
                result = {
                    "status": "error",
                    "message": f"Unknown query type: {query_type}"
                }

            processing_time = (time.time() - start_time) * 1000

            # Update statistics
            self.stats["total_queries"] += 1
            self.stats["queries_by_type"][query_type] = \
                self.stats["queries_by_type"].get(query_type, 0) + 1

            total = self.stats["total_queries"]
            current_avg = self.stats["avg_response_time_ms"]
            self.stats["avg_response_time_ms"] = (
                (current_avg * (total - 1) + processing_time) / total
            )

            return RealTimeResponse(
                query_type=query_type,
                data=result,
                insights=result.get("insights", []),
                alerts=result.get("alerts", []),
                timestamp=datetime.now(),
                processing_time_ms=processing_time
            )

        except Exception as e:
            processing_time = (time.time() - start_time) * 1000
            return RealTimeResponse(
                query_type=query.query_type,
                data={"status": "error", "error": str(e)},
                insights=[],
                alerts=[],
                timestamp=datetime.now(),
                processing_time_ms=processing_time
            )

    async def _query_tbs_status(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Query current TBS production status."""
        # Get latest TBS data
        current_data = await self.pipeline.get_current_data()
        tbs_data = current_data.get("current_data", {}).get("tbs_production")

        if not tbs_data:
            return {
                "status": "no_data",
                "message": "No TBS data available"
            }

        processed_data = tbs_data.get("processed_data", {})
        efficiency = processed_data.get("processed_data", {}).get("efficiency", 0)
        status = processed_data.get("processed_data", {}).get("efficiency_status", "unknown")

        # Generate insights
        insights = []
        if efficiency < 0.80:
            insights.append("TBS efficiency is below optimal threshold (80%)")
            insights.append("Consider checking mill parameters and fruit quality")
        elif efficiency > 0.87:
            insights.append("TBS efficiency is excellent, maintaining high performance")
        else:
            insights.append("TBS efficiency is within acceptable range")

        # Check for anomalies
        alerts = []
        for anomaly in processed_data.get("anomalies", []):
            alerts.append({
                "type": anomaly.get("type"),
                "severity": anomaly.get("severity"),
                "message": anomaly.get("message")
            })

        return {
            "status": "success",
            "efficiency": efficiency,
            "status": status,
            "source": processed_data.get("processed_data", {}).get("source"),
            "timestamp": processed_data.get("timestamp"),
            "insights": insights,
            "alerts": alerts,
            "data": processed_data
        }

    async def _query_weather_impact(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Query weather impact on operations."""
        current_data = await self.pipeline.get_current_data()
        weather_data = current_data.get("current_data", {}).get("weather")

        if not weather_data:
            return {
                "status": "no_data",
                "message": "No weather data available"
            }

        processed_data = weather_data.get("processed_data", {})
        weather = processed_data.get("processed_data", {})

        temp = weather.get("temperature", 0)
        rainfall = weather.get("rainfall", 0)
        humidity = weather.get("humidity", 0)
        impact = weather.get("production_impact", "unknown")

        insights = []
        alerts = []

        if rainfall > 50:
            insights.append("Heavy rain detected - potential delays in TBS collection")
            alerts.append({
                "type": "weather",
                "severity": "medium",
                "message": f"Heavy rain ({rainfall}mm) may impact harvesting operations"
            })
        elif temp > 35:
            insights.append("High temperature detected - risk of heat stress for workers")
            alerts.append({
                "type": "weather",
                "severity": "medium",
                "message": f"High temperature ({temp}°C) - ensure adequate hydration and rest breaks"
            })

        if impact != "normal_conditions":
            insights.append(f"Weather impact assessment: {impact}")

        return {
            "status": "success",
            "temperature": temp,
            "humidity": humidity,
            "rainfall": rainfall,
            "production_impact": impact,
            "insights": insights,
            "alerts": alerts,
            "data": processed_data
        }

    async def _query_equipment_health(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Query equipment health status."""
        current_data = await self.pipeline.get_current_data()
        equipment_data = current_data.get("current_data", {}).get("equipment", [])

        if not equipment_data:
            return {
                "status": "no_data",
                "message": "No equipment data available"
            }

        # Analyze equipment status
        device_health = []
        alerts = []

        for equipment in equipment_data[:5]:  # Last 5 devices
            processed = equipment.get("processed_data", {}).get("processed_data", {})
            device_id = processed.get("device_id", "unknown")
            status = processed.get("status_category", "unknown")
            health_score = processed.get("health_score", 0)
            recommendation = processed.get("recommendation", "")

            device_health.append({
                "device_id": device_id,
                "status": status,
                "health_score": health_score,
                "recommendation": recommendation
            })

            # Generate alerts for problematic equipment
            if health_score < 60:
                alerts.append({
                    "type": "equipment",
                    "severity": "high" if health_score < 40 else "medium",
                    "message": f"Device {device_id} health score: {health_score}% - {recommendation}"
                })

        insights = [
            f"Monitoring {len(device_health)} equipment devices",
            f"Average health score: {sum(d['health_score'] for d in device_health) / len(device_health):.1f}%"
        ]

        critical_count = sum(1 for d in device_health if d["health_score"] < 40)
        if critical_count > 0:
            insights.append(f"{critical_count} devices require immediate attention")

        return {
            "status": "success",
            "device_count": len(device_health),
            "device_health": device_health,
            "insights": insights,
            "alerts": alerts
        }

    async def _query_quality_metrics(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Query quality control metrics."""
        current_data = await self.pipeline.get_current_data()
        quality_data = current_data.get("current_data", {}).get("quality")

        if not quality_data:
            return {
                "status": "no_data",
                "message": "No quality data available"
            }

        processed = quality_data.get("processed_data", {}).get("processed_data", {})

        moisture = processed.get("moisture", 0)
        fffa = processed.get("fffa", 0)
        dirt = processed.get("dirt", 0)
        grade = processed.get("grade", "unknown")

        insights = []
        alerts = []

        # Quality assessments
        if moisture > 10:
            insights.append("Moisture content is above optimal range (>10%)")
            alerts.append({
                "type": "quality",
                "severity": "high",
                "message": f"High moisture content: {moisture}%"
            })
        else:
            insights.append("Moisture content within acceptable range")

        if fffa > 5:
            insights.append("FFFA levels are elevated (>5%)")
            alerts.append({
                "type": "quality",
                "severity": "medium",
                "message": f"High FFFA: {fffa}%"
            })

        return {
            "status": "success",
            "moisture": moisture,
            "fffa": fffa,
            "dirt": dirt,
            "grade": grade,
            "sample_id": processed.get("sample_id"),
            "insights": insights,
            "alerts": alerts,
            "data": quality_data.get("processed_data")
        }

    async def _query_production_overview(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Query comprehensive production overview."""
        # Get data from all sources
        current_data = await self.pipeline.get_current_data()
        metrics = await self.pipeline.get_pipeline_metrics()

        tbs = current_data.get("current_data", {}).get("tbs_production")
        weather = current_data.get("current_data", {}).get("weather")
        equipment = current_data.get("current_data", {}).get("equipment", [])
        quality = current_data.get("current_data", {}).get("quality")

        # Calculate overview metrics
        overview = {
            "tbs_production": {
                "status": "active" if tbs else "no_data",
                "efficiency": tbs.get("processed_data", {}).get("processed_data", {}).get("efficiency") if tbs else None
            },
            "weather": {
                "status": "active" if weather else "no_data",
                "temperature": weather.get("processed_data", {}).get("processed_data", {}).get("temperature") if weather else None
            },
            "equipment": {
                "active_devices": len(equipment),
                "status": "monitoring"
            },
            "quality": {
                "status": "active" if quality else "no_data",
                "grade": quality.get("processed_data", {}).get("processed_data", {}).get("grade") if quality else None
            }
        }

        # Generate insights
        insights = [
            "Production overview generated",
            f"Monitoring {len(equipment)} equipment devices",
            "All systems operational" if metrics.get("metrics", {}).get("error_rate", 1) < 0.05 else "Some systems require attention"
        ]

        alerts = []

        # Check for issues
        if tbs:
            efficiency = tbs.get("processed_data", {}).get("processed_data", {}).get("efficiency", 0)
            if efficiency < 0.80:
                alerts.append({
                    "type": "production",
                    "severity": "high",
                    "message": f"TBS efficiency below target: {efficiency:.2%}"
                })

        return {
            "status": "success",
            "overview": overview,
            "pipeline_metrics": metrics.get("metrics", {}),
            "insights": insights,
            "alerts": alerts
        }

    async def _query_active_alerts(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Query active alerts."""
        severity_filter = parameters.get("severity")
        alert_type_filter = parameters.get("type")

        # Get active alerts from alert processor
        alert_processor_stats = await self.alert_processor.get_alert_statistics()

        # Get recent alert events
        alert_events = self.pipeline.event_bus.get_event_history(EventType.ALERT_TRIGGERED, limit=20)

        alerts = []
        for event in alert_events:
            alert_data = event.get("data", {})
            alerts.append({
                "alert_id": alert_data.get("alert_id"),
                "type": alert_data.get("type"),
                "severity": alert_data.get("severity"),
                "message": alert_data.get("message"),
                "timestamp": alert_data.get("timestamp"),
                "source": event.get("source")
            })

        # Apply filters
        if severity_filter:
            alerts = [a for a in alerts if a.get("severity") == severity_filter]

        if alert_type_filter:
            alerts = [a for a in alerts if a.get("type") == alert_type_filter]

        insights = [
            f"Found {len(alerts)} active alerts",
            f"Critical alerts: {sum(1 for a in alerts if a.get('severity') == 'critical')}",
            f"High priority: {sum(1 for a in alerts if a.get('severity') == 'high')}"
        ]

        return {
            "status": "success",
            "alert_count": len(alerts),
            "alerts": alerts,
            "insights": insights,
            "statistics": alert_processor_stats
        }

    async def _query_pipeline_health(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Query pipeline health and performance."""
        metrics = await self.pipeline.get_pipeline_metrics()

        # Extract key metrics
        pipeline_metrics = metrics.get("metrics", {})
        component_status = metrics.get("component_status", {})

        # Assess health
        health_score = 100
        health_issues = []

        error_rate = pipeline_metrics.get("error_rate", 0)
        if error_rate > 0.05:
            health_score -= 30
            health_issues.append(f"High error rate: {error_rate:.2%}")

        avg_latency = pipeline_metrics.get("avg_latency_ms", 0)
        if avg_latency > 5000:
            health_score -= 20
            health_issues.append(f"High latency: {avg_latency:.0f}ms")

        msg_rate = pipeline_metrics.get("messages_per_second", 0)
        if msg_rate < 10:
            health_score -= 10
            health_issues.append(f"Low throughput: {msg_rate:.1f} msg/s")

        # Generate insights
        insights = [
            f"Pipeline health score: {health_score}/100",
            f"Processing {pipeline_metrics.get('messages_per_second', 0):.1f} messages/second",
            f"Average latency: {pipeline_metrics.get('avg_latency_ms', 0):.0f}ms",
            f"Error rate: {pipeline_metrics.get('error_rate', 0):.2%}"
        ]

        if not health_issues:
            insights.append("All systems operating normally")
        else:
            insights.extend(health_issues)

        alerts = []
        if health_score < 70:
            alerts.append({
                "type": "pipeline",
                "severity": "high" if health_score < 50 else "medium",
                "message": f"Pipeline health degraded: {health_score}/100"
            })

        return {
            "status": "success",
            "health_score": health_score,
            "metrics": pipeline_metrics,
            "component_status": {
                "validator": component_status.get("validator", {}).get("statistics", {}),
                "alert_processor": component_status.get("alert_processor", {}).get("statistics", {}),
                "event_bus": component_status.get("event_bus", {}).get("statistics", {})
            },
            "insights": insights,
            "alerts": alerts
        }

    async def start_monitoring(self) -> Dict[str, Any]:
        """Start real-time monitoring."""
        result = await self.pipeline.start()
        return {
            "status": "monitoring_started",
            **result
        }

    async def stop_monitoring(self) -> Dict[str, Any]:
        """Stop real-time monitoring."""
        result = await self.pipeline.stop()
        return {
            "status": "monitoring_stopped",
            **result
        }

    async def ingest_manual_data(
        self,
        stream_type: str,
        data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Manually ingest data into the pipeline.

        Args:
            stream_type: Type of data stream
            data: Data to ingest

        Returns:
            Ingestion result
        """
        stream_type_enum = StreamType(stream_type)
        result = await self.pipeline.ingest_data(stream_type_enum, data)
        return result

    def get_statistics(self) -> Dict[str, Any]:
        """Get agent statistics."""
        return {
            "status": "success",
            "statistics": {
                "total_queries": self.stats["total_queries"],
                "queries_by_type": self.stats["queries_by_type"],
                "avg_response_time_ms": round(self.stats["avg_response_time_ms"], 2),
                "alerts_processed": self.stats["alerts_processed"],
                "anomalies_detected": self.stats["anomalies_detected"]
            },
            "capabilities": {
                "live_data_query": True,
                "real_time_alerts": True,
                "anomaly_detection": True,
                "production_monitoring": True,
                "weather_integration": True,
                "equipment_health": True,
                "quality_tracking": True,
                "pipeline_monitoring": True
            }
        }

    def clear_statistics(self) -> None:
        """Clear agent statistics."""
        self.stats = {
            "total_queries": 0,
            "queries_by_type": {},
            "avg_response_time_ms": 0.0,
            "alerts_processed": 0,
            "anomalies_detected": 0
        }
