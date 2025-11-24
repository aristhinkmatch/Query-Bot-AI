"""
Stream Processors - Task 15
Palm Plantation Intelligence System

Real-time stream processing for plantation data, including TBS production,
weather, equipment status, and quality metrics with anomaly detection.
"""

import asyncio
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable, AsyncIterator
from dataclasses import dataclass, asdict
from enum import Enum
import statistics
import json


class StreamProcessorType(Enum):
    """Stream processor types."""
    TBS_PRODUCTION = "tbs_production"
    WEATHER = "weather"
    EQUIPMENT = "equipment"
    QUALITY = "quality"
    INVENTORY = "inventory"
    AGGREGATION = "aggregation"
    ANOMALY_DETECTION = "anomaly_detection"


class ProcessingStage(Enum):
    """Processing pipeline stages."""
    INGESTION = "ingestion"
    VALIDATION = "validation"
    TRANSFORMATION = "transformation"
    ENRICHMENT = "enrichment"
    AGGREGATION = "aggregation"
    OUTPUT = "output"


@dataclass
class ProcessedData:
    """Processed streaming data."""
    stream_type: str
    original_data: Dict[str, Any]
    processed_data: Dict[str, Any]
    metrics: Dict[str, Any]
    anomalies: List[Dict[str, Any]]
    timestamp: datetime
    processing_time_ms: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "stream_type": self.stream_type,
            "original_data": self.original_data,
            "processed_data": self.processed_data,
            "metrics": self.metrics,
            "anomalies": self.anomalies,
            "timestamp": self.timestamp.isoformat(),
            "processing_time_ms": self.processing_time_ms
        }


@dataclass
class StreamMetrics:
    """Stream processing metrics."""
    messages_processed: int
    messages_per_second: float
    avg_processing_time_ms: float
    error_rate: float
    throughput_mbps: float
    active_streams: int


class BaseStreamProcessor:
    """Base class for stream processors."""

    def __init__(self, processor_type: StreamProcessorType):
        """Initialize stream processor."""
        self.processor_type = processor_type
        self.stats = {
            "messages_processed": 0,
            "total_processing_time": 0.0,
            "errors": 0,
            "last_processed": None
        }

    async def process(self, data: Dict[str, Any]) -> ProcessedData:
        """
        Process incoming data.

        Args:
            data: Raw data to process

        Returns:
            ProcessedData with results
        """
        start_time = time.time()

        try:
            # Validate data
            validated = await self._validate(data)

            # Transform data
            transformed = await self._transform(validated)

            # Enrich data
            enriched = await self._enrich(transformed)

            # Detect anomalies
            anomalies = await self._detect_anomalies(enriched)

            # Calculate metrics
            metrics = await self._calculate_metrics(enriched)

            processing_time = (time.time() - start_time) * 1000

            # Update statistics
            self.stats["messages_processed"] += 1
            self.stats["total_processing_time"] += processing_time
            self.stats["last_processed"] = datetime.now()

            result = ProcessedData(
                stream_type=self.processor_type.value,
                original_data=data,
                processed_data=enriched,
                metrics=metrics,
                anomalies=anomalies,
                timestamp=datetime.now(),
                processing_time_ms=processing_time
            )

            return result

        except Exception as e:
            self.stats["errors"] += 1
            raise

    async def _validate(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate incoming data."""
        # Basic validation - override in subclasses
        return data

    async def _transform(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Transform data."""
        # Basic transformation - override in subclasses
        return data

    async def _enrich(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Enrich data with additional information."""
        # Add timestamp and metadata
        enriched = data.copy()
        enriched["processed_at"] = datetime.now().isoformat()
        enriched["processor"] = self.processor_type.value
        return enriched

    async def _detect_anomalies(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Detect anomalies in data."""
        # Basic anomaly detection - override in subclasses
        return []

    async def _calculate_metrics(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate processing metrics."""
        return {
            "record_count": 1,
            "field_count": len(data),
            "timestamp": datetime.now().isoformat()
        }

    def get_statistics(self) -> Dict[str, Any]:
        """Get processor statistics."""
        avg_time = (
            self.stats["total_processing_time"] / self.stats["messages_processed"]
            if self.stats["messages_processed"] > 0 else 0
        )

        error_rate = (
            self.stats["errors"] / max(1, self.stats["messages_processed"])
        )

        return {
            "processor_type": self.processor_type.value,
            "messages_processed": self.stats["messages_processed"],
            "avg_processing_time_ms": round(avg_time, 2),
            "error_count": self.stats["errors"],
            "error_rate": round(error_rate, 4),
            "last_processed": self.stats["last_processed"].isoformat() if self.stats["last_processed"] else None
        }


class TBSProductionProcessor(BaseStreamProcessor):
    """TBS production stream processor."""

    def __init__(self):
        """Initialize TBS processor."""
        super().__init__(StreamProcessorType.TBS_PRODUCTION)
        self.historical_data: List[Dict[str, Any]] = []
        self.efficiency_baseline = 0.85

    async def _validate(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate TBS production data."""
        required_fields = ["tbs_receive", "ffb_process", "source"]
        for field in required_fields:
            if field not in data:
                raise ValueError(f"Missing required field: {field}")

        return data

    async def _transform(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Transform TBS production data."""
        transformed = data.copy()

        # Calculate efficiency
        if data["tbs_receive"] > 0:
            efficiency = data["ffb_process"] / data["tbs_receive"]
            transformed["efficiency"] = round(efficiency, 4)
        else:
            transformed["efficiency"] = 0.0

        # Add derived metrics
        transformed["waste"] = data["tbs_receive"] - data["ffb_process"]
        transformed["waste_percentage"] = round(
            (transformed["waste"] / data["tbs_receive"]) * 100 if data["tbs_receive"] > 0 else 0,
            2
        )

        return transformed

    async def _enrich(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Enrich TBS data."""
        enriched = await super()._enrich(data)

        # Add efficiency status
        efficiency = data.get("efficiency", 0)
        if efficiency >= 0.87:
            enriched["efficiency_status"] = "excellent"
        elif efficiency >= 0.83:
            enriched["efficiency_status"] = "good"
        elif efficiency >= 0.80:
            enriched["efficiency_status"] = "acceptable"
        else:
            enriched["efficiency_status"] = "poor"

        # Add trend
        if len(self.historical_data) > 0:
            last_efficiency = self.historical_data[-1].get("efficiency", 0)
            if efficiency > last_efficiency * 1.01:
                enriched["trend"] = "increasing"
            elif efficiency < last_efficiency * 0.99:
                enriched["trend"] = "decreasing"
            else:
                enriched["trend"] = "stable"
        else:
            enriched["trend"] = "baseline"

        return enriched

    async def _detect_anomalies(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Detect TBS production anomalies."""
        anomalies = []
        efficiency = data.get("efficiency", 0)

        # Low efficiency anomaly
        if efficiency < 0.80:
            anomalies.append({
                "type": "low_efficiency",
                "severity": "high",
                "value": efficiency,
                "threshold": 0.80,
                "message": f"TBS efficiency below threshold: {efficiency:.3f}"
            })

        # Sudden drop anomaly
        if len(self.historical_data) > 0:
            last_efficiency = self.historical_data[-1].get("efficiency", 0)
            if efficiency < last_efficiency * 0.95:
                anomalies.append({
                    "type": "efficiency_drop",
                    "severity": "medium",
                    "current": efficiency,
                    "previous": last_efficiency,
                    "drop_percentage": round((last_efficiency - efficiency) / last_efficiency * 100, 2),
                    "message": f"Efficiency dropped by {round((last_efficiency - efficiency) / last_efficiency * 100, 2)}%"
                })

        # Update historical data
        self.historical_data.append(data.copy())
        if len(self.historical_data) > 1000:
            self.historical_data = self.historical_data[-1000:]

        return anomalies


class WeatherProcessor(BaseStreamProcessor):
    """Weather data stream processor."""

    def __init__(self):
        """Initialize weather processor."""
        super().__init__(StreamProcessorType.WEATHER)
        self.weather_history: List[Dict[str, Any]] = []

    async def _validate(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate weather data."""
        required_fields = ["temperature", "humidity", "location"]
        for field in required_fields:
            if field not in data:
                raise ValueError(f"Missing required field: {field}")

        return data

    async def _transform(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Transform weather data."""
        transformed = data.copy()

        # Calculate heat index
        temp = data.get("temperature", 0)
        humidity = data.get("humidity", 0)

        if temp > 0 and humidity > 0:
            heat_index = temp + (0.33 * humidity) - 0.7
            transformed["heat_index"] = round(heat_index, 2)

        # Add comfort level
        if temp >= 24 and temp <= 28 and humidity >= 40 and humidity <= 60:
            transformed["comfort_level"] = "optimal"
        elif temp >= 20 and temp <= 32 and humidity >= 30 and humidity <= 70:
            transformed["comfort_level"] = "acceptable"
        else:
            transformed["comfort_level"] = "stressful"

        return transformed

    async def _enrich(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Enrich weather data."""
        enriched = await super()._enrich(data)

        # Add production impact assessment
        temp = data.get("temperature", 0)
        rainfall = data.get("rainfall", 0)

        if rainfall > 50:
            enriched["production_impact"] = "high_rain_possible_delay"
        elif temp > 35:
            enriched["production_impact"] = "heat_stress_likely"
        elif temp < 20:
            enriched["production_impact"] = "cool_conditions_good"
        else:
            enriched["production_impact"] = "normal_conditions"

        # Add weather trend
        if len(self.weather_history) > 0:
            last_temp = self.weather_history[-1].get("temperature", 0)
            if temp > last_temp + 2:
                enriched["temp_trend"] = "rising"
            elif temp < last_temp - 2:
                enriched["temp_trend"] = "falling"
            else:
                enriched["temp_trend"] = "stable"
        else:
            enriched["temp_trend"] = "baseline"

        return enriched

    async def _detect_anomalies(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Detect weather anomalies."""
        anomalies = []
        temp = data.get("temperature", 0)
        humidity = data.get("humidity", 0)

        # Extreme temperature
        if temp > 40:
            anomalies.append({
                "type": "extreme_heat",
                "severity": "high",
                "value": temp,
                "threshold": 40,
                "message": f"Extreme heat detected: {temp}°C"
            })
        elif temp < 15:
            anomalies.append({
                "type": "extreme_cold",
                "severity": "medium",
                "value": temp,
                "threshold": 15,
                "message": f"Unusually cold: {temp}°C"
            })

        # High humidity
        if humidity > 95:
            anomalies.append({
                "type": "high_humidity",
                "severity": "medium",
                "value": humidity,
                "threshold": 95,
                "message": f"Very high humidity: {humidity}%"
            })

        # Update history
        self.weather_history.append(data.copy())
        if len(self.weather_history) > 100:
            self.weather_history = self.weather_history[-100:]

        return anomalies


class EquipmentProcessor(BaseStreamProcessor):
    """Equipment status stream processor."""

    def __init__(self):
        """Initialize equipment processor."""
        super().__init__(StreamProcessorType.EQUIPMENT)
        self.equipment_history: Dict[str, List[Dict[str, Any]]] = {}

    async def _validate(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate equipment data."""
        required_fields = ["device_id", "status"]
        for field in required_fields:
            if field not in data:
                raise ValueError(f"Missing required field: {field}")

        return data

    async def _transform(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Transform equipment data."""
        transformed = data.copy()

        # Add status category
        status = data.get("status", "").lower()
        if status in ["running", "operational"]:
            transformed["status_category"] = "operational"
        elif status in ["stopped", "idle"]:
            transformed["status_category"] = "idle"
        elif status in ["maintenance", "repair"]:
            transformed["status_category"] = "maintenance"
        elif status in ["error", "fault", "failure"]:
            transformed["status_category"] = "error"
        else:
            transformed["status_category"] = "unknown"

        return transformed

    async def _enrich(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Enrich equipment data."""
        enriched = await super()._enrich(data)

        # Add health score
        health_score = 100

        temp = data.get("temperature", 25)  # Assume 25°C baseline
        if temp > 50:
            health_score -= 30
        elif temp > 45:
            health_score -= 15

        vibration = data.get("vibration", 0)
        if vibration > 10:
            health_score -= 25
        elif vibration > 5:
            health_score -= 10

        status = data.get("status_category", "unknown")
        if status == "error":
            health_score -= 50
        elif status == "maintenance":
            health_score -= 20

        enriched["health_score"] = max(0, health_score)

        # Add recommendation
        if health_score >= 80:
            enriched["recommendation"] = "normal_operation"
        elif health_score >= 60:
            enriched["recommendation"] = "monitor_closely"
        elif health_score >= 40:
            enriched["recommendation"] = "schedule_maintenance"
        else:
            enriched["recommendation"] = "immediate_attention"

        return enriched

    async def _detect_anomalies(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Detect equipment anomalies."""
        anomalies = []
        device_id = data.get("device_id", "unknown")

        # Initialize device history
        if device_id not in self.equipment_history:
            self.equipment_history[device_id] = []

        # Temperature anomaly
        temp = data.get("temperature", 25)
        if temp > 50:
            anomalies.append({
                "type": "overheating",
                "severity": "critical",
                "device_id": device_id,
                "value": temp,
                "threshold": 50,
                "message": f"Device {device_id} overheating: {temp}°C"
            })

        # Vibration anomaly
        vibration = data.get("vibration", 0)
        if vibration > 15:
            anomalies.append({
                "type": "excessive_vibration",
                "severity": "high",
                "device_id": device_id,
                "value": vibration,
                "threshold": 15,
                "message": f"Excessive vibration on {device_id}: {vibration}"
            })

        # Status change anomaly
        history = self.equipment_history[device_id]
        if len(history) > 0:
            last_status = history[-1].get("status_category", "unknown")
            current_status = data.get("status_category", "unknown")
            if last_status == "operational" and current_status == "error":
                anomalies.append({
                    "type": "unexpected_downtime",
                    "severity": "critical",
                    "device_id": device_id,
                    "previous_status": last_status,
                    "current_status": current_status,
                    "message": f"Device {device_id} unexpectedly stopped"
                })

        # Update history
        history.append(data.copy())
        if len(history) > 100:
            history[-100:]

        return anomalies


class StreamProcessorManager:
    """Manager for all stream processors."""

    def __init__(self):
        """Initialize processor manager."""
        self.processors: Dict[StreamProcessorType, BaseStreamProcessor] = {
            StreamProcessorType.TBS_PRODUCTION: TBSProductionProcessor(),
            StreamProcessorType.WEATHER: WeatherProcessor(),
            StreamProcessorType.EQUIPMENT: EquipmentProcessor()
        }

    async def process_data(
        self,
        stream_type: str,
        data: Dict[str, Any]
    ) -> Optional[ProcessedData]:
        """
        Process data with appropriate processor.

        Args:
            stream_type: Type of stream
            data: Data to process

        Returns:
            ProcessedData or None if processor not found
        """
        try:
            processor_type = StreamProcessorType(stream_type)
            processor = self.processors.get(processor_type)

            if not processor:
                return None

            result = await processor.process(data)
            return result

        except Exception as e:
            print(f"Error processing data: {str(e)}")
            return None

    async def batch_process(
        self,
        stream_data: Dict[str, List[Dict[str, Any]]]
    ) -> Dict[str, List[ProcessedData]]:
        """
        Process multiple data streams in batch.

        Args:
            stream_data: Dictionary mapping stream types to data lists

        Returns:
            Dictionary mapping stream types to processed data lists
        """
        results = {}

        for stream_type, data_list in stream_data.items():
            processor_results = []
            for data in data_list:
                result = await self.process_data(stream_type, data)
                if result:
                    processor_results.append(result)
            results[stream_type] = processor_results

        return results

    def get_all_statistics(self) -> Dict[str, Any]:
        """Get statistics from all processors."""
        return {
            "processors": {
                processor_type.value: processor.get_statistics()
                for processor_type, processor in self.processors.items()
            },
            "total_messages": sum(
                p.stats["messages_processed"]
                for p in self.processors.values()
            ),
            "total_errors": sum(
                p.stats["errors"]
                for p in self.processors.values()
            )
        }
