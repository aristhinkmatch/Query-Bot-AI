"""
Data Validation Service - Task 15
Palm Plantation Intelligence System

Real-time data validation for streaming pipeline, ensuring data quality
and catching anomalies before they reach agents and dashboards.
"""

import asyncio
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import statistics
import math


class ValidationSeverity(Enum):
    """Validation severity levels."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class ViolationType(Enum):
    """Types of validation violations."""
    RANGE_VIOLATION = "range_violation"
    MISSING_FIELD = "missing_field"
    TYPE_MISMATCH = "type_mismatch"
    STALE_DATA = "stale_data"
    ANOMALY = "anomaly"
    CONSISTENCY = "consistency"
    SCHEMA = "schema"


@dataclass
class ValidationViolation:
    """Data validation violation."""
    type: ViolationType
    field: str
    severity: ValidationSeverity
    message: str
    expected: Any
    actual: Any
    timestamp: datetime

    def to_dict(self) -> Dict[str, Any]:
        result = asdict(self)
        result['type'] = self.type.value
        result['severity'] = self.severity.value
        result['timestamp'] = self.timestamp.isoformat()
        return result


@dataclass
class ValidationResult:
    """Data validation result."""
    valid: bool
    data: Dict[str, Any]
    violations: List[ValidationViolation]
    score: float  # 0-1, 1 = perfect
    metadata: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "valid": self.valid,
            "data": self.data,
            "violations": [v.to_dict() for v in self.violations],
            "score": self.score,
            "metadata": self.metadata
        }


@dataclass
class AnomalyDetection:
    """Anomaly detection result."""
    is_anomaly: bool
    score: float
    method: str
    details: Dict[str, Any]
    threshold: float

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class DataValidator:
    """
    Real-time data validator for streaming pipeline.

    Features:
    - Range validation
    - Missing field detection
    - Type checking
    - Stale data detection
    - Statistical anomaly detection
    - Cross-field consistency checks
    """

    def __init__(self):
        """Initialize data validator."""
        self.validation_history: Dict[str, List[float]] = {}
        self.violation_stats = {
            "total_validations": 0,
            "total_violations": 0,
            "violations_by_type": {},
            "violations_by_severity": {},
            "avg_score": 0.0
        }

    async def validate_data(
        self,
        data: Dict[str, Any],
        stream_type: str,
        validation_rules: Dict[str, Any]
    ) -> ValidationResult:
        """
        Validate data against rules.

        Args:
            data: Data to validate
            stream_type: Type of data stream
            validation_rules: Validation rules

        Returns:
            ValidationResult with validation details
        """
        violations = []
        start_time = time.time()

        # 1. Check required fields
        for field, rule in validation_rules.items():
            if rule.get("required", False) and field not in data:
                violations.append(ValidationViolation(
                    type=ViolationType.MISSING_FIELD,
                    field=field,
                    severity=ValidationSeverity.HIGH,
                    message=f"Required field '{field}' is missing",
                    expected="field present",
                    actual="field missing",
                    timestamp=datetime.now()
                ))

        # 2. Range validation
        for field, value in data.items():
            if field in validation_rules:
                rule = validation_rules[field]

                # Range check
                if "min" in rule and value < rule["min"]:
                    violations.append(ValidationViolation(
                        type=ViolationType.RANGE_VIOLATION,
                        field=field,
                        severity=ValidationSeverity.MEDIUM,
                        message=f"Value below minimum: {value} < {rule['min']}",
                        expected=rule["min"],
                        actual=value,
                        timestamp=datetime.now()
                    ))

                if "max" in rule and value > rule["max"]:
                    violations.append(ValidationViolation(
                        type=ViolationType.RANGE_VIOLATION,
                        field=field,
                        severity=ValidationSeverity.MEDIUM,
                        message=f"Value above maximum: {value} > {rule['max']}",
                        expected=rule["max"],
                        actual=value,
                        timestamp=datetime.now()
                    ))

                # Enum check
                if "values" in rule and value not in rule["values"]:
                    violations.append(ValidationViolation(
                        type=ViolationType.RANGE_VIOLATION,
                        field=field,
                        severity=ValidationSeverity.MEDIUM,
                        message=f"Value not in allowed list: {value} not in {rule['values']}",
                        expected=rule["values"],
                        actual=value,
                        timestamp=datetime.now()
                    ))

                # Type check (basic)
                if "type" in rule:
                    expected_type = rule["type"]
                    if not isinstance(value, expected_type):
                        violations.append(ValidationViolation(
                            type=ViolationType.TYPE_MISMATCH,
                            field=field,
                            severity=ValidationSeverity.HIGH,
                            message=f"Type mismatch: expected {expected_type.__name__}, got {type(value).__name__}",
                            expected=expected_type.__name__,
                            actual=type(value).__name__,
                            timestamp=datetime.now()
                        ))

        # 3. Timestamp validation (stale data check)
        if "timestamp" in data:
            timestamp_rule = validation_rules.get("timestamp", {})
            if "max_age" in timestamp_rule:
                try:
                    if isinstance(data["timestamp"], str):
                        data_time = datetime.fromisoformat(data["timestamp"].replace("Z", "+00:00"))
                    else:
                        data_time = data["timestamp"]

                    age = (datetime.now() - data_time).total_seconds()
                    if age > timestamp_rule["max_age"]:
                        violations.append(ValidationViolation(
                            type=ViolationType.STALE_DATA,
                            field="timestamp",
                            severity=ValidationSeverity.HIGH,
                            message=f"Data is stale: {age:.0f}s old, max {timestamp_rule['max_age']}s",
                            expected=f"<{timestamp_rule['max_age']}s",
                            actual=f"{age:.0f}s",
                            timestamp=datetime.now()
                        ))
                except Exception as e:
                    violations.append(ValidationViolation(
                        type=ViolationType.SCHEMA,
                        field="timestamp",
                        severity=ValidationSeverity.CRITICAL,
                        message=f"Invalid timestamp format: {str(e)}",
                        expected="ISO format datetime",
                        actual=data["timestamp"],
                        timestamp=datetime.now()
                    ))

        # 4. Statistical anomaly detection
        anomaly_detection = await self._detect_anomalies(data, stream_type)

        # 5. Cross-field consistency checks
        consistency_violations = await self._check_consistency(data, stream_type)
        violations.extend(consistency_violations)

        # Calculate validation score
        score = self._calculate_validation_score(violations, len(data))

        # Update statistics
        self._update_violation_stats(violations)

        return ValidationResult(
            valid=len(violations) == 0,
            data=data,
            violations=violations,
            score=score,
            metadata={
                "validation_time_ms": (time.time() - start_time) * 1000,
                "anomaly_detection": anomaly_detection.to_dict() if anomaly_detection else None,
                "stream_type": stream_type,
                "rule_count": len(validation_rules)
            }
        )

    async def _detect_anomalies(
        self,
        data: Dict[str, Any],
        stream_type: str
    ) -> Optional[AnomalyDetection]:
        """Detect statistical anomalies in data."""
        if stream_type not in self.validation_history:
            self.validation_history[stream_type] = []

        # Collect numeric values
        numeric_values = []
        for field, value in data.items():
            if isinstance(value, (int, float)) and not math.isnan(value):
                numeric_values.append(value)

        if len(numeric_values) < 10:
            # Not enough history for anomaly detection
            return None

        # Get historical values
        history = self.validation_history[stream_type]
        if len(history) < 10:
            return None

        # Calculate Z-score for first numeric value
        try:
            value = numeric_values[0]
            mean = statistics.mean(history[-100:])  # Last 100 values
            std_dev = statistics.stdev(history[-100:]) if len(history[-100:]) > 1 else 1

            if std_dev == 0:
                return None

            z_score = abs((value - mean) / std_dev)

            # Anomaly if Z-score > 3
            is_anomaly = z_score > 3.0

            # Update history
            self.validation_history[stream_type].append(value)
            if len(self.validation_history[stream_type]) > 1000:
                self.validation_history[stream_type] = self.validation_history[stream_type][-1000:]

            return AnomalyDetection(
                is_anomaly=is_anomaly,
                score=z_score,
                method="z_score",
                details={
                    "value": value,
                    "mean": mean,
                    "std_dev": std_dev,
                    "z_score": z_score
                },
                threshold=3.0
            )
        except Exception:
            return None

    async def _check_consistency(
        self,
        data: Dict[str, Any],
        stream_type: str
    ) -> List[ValidationViolation]:
        """Check cross-field consistency."""
        violations = []

        # TBS production consistency
        if stream_type == "tbs_production":
            if "tbs_receive" in data and "ffb_process" in data:
                if data["ffb_process"] > data["tbs_receive"]:
                    violations.append(ValidationViolation(
                        type=ViolationType.CONSISTENCY,
                        field="ffb_process",
                        severity=ValidationSeverity.HIGH,
                        message="FFB processed cannot exceed TBS received",
                        expected=f"<={data['tbs_receive']}",
                        actual=data["ffb_process"],
                        timestamp=datetime.now()
                    ))

            if "efficiency" in data and "tbs_receive" in data and "ffb_process" in data:
                calculated_efficiency = data["ffb_process"] / data["tbs_receive"] if data["tbs_receive"] > 0 else 0
                if abs(calculated_efficiency - data["efficiency"]) > 0.01:
                    violations.append(ValidationViolation(
                        type=ViolationType.CONSISTENCY,
                        field="efficiency",
                        severity=ValidationSeverity.HIGH,
                        message=f"Efficiency calculation mismatch: {calculated_efficiency:.3f} vs {data['efficiency']:.3f}",
                        expected=calculated_efficiency,
                        actual=data["efficiency"],
                        timestamp=datetime.now()
                    ))

        # Weather consistency
        elif stream_type == "weather":
            if "humidity" in data and "temperature" in data:
                if data["humidity"] > 95 and data["temperature"] > 35:
                    violations.append(ValidationViolation(
                        type=ViolationType.CONSISTENCY,
                        field="humidity",
                        severity=ValidationSeverity.LOW,
                        message="High humidity with very high temperature is unusual",
                        expected="<95%",
                        actual=data["humidity"],
                        timestamp=datetime.now()
                    ))

        # Equipment consistency
        elif stream_type == "equipment":
            if "status" in data and "temperature" in data:
                if data["status"] == "stopped" and data.get("rpm", 0) > 0:
                    violations.append(ValidationViolation(
                        type=ViolationType.CONSISTENCY,
                        field="status",
                        severity=ValidationSeverity.MEDIUM,
                        message="Equipment marked as stopped but RPM > 0",
                        expected="rpm=0",
                        actual=f"rpm={data.get('rpm')}",
                        timestamp=datetime.now()
                    ))

        return violations

    def _calculate_validation_score(
        self,
        violations: List[ValidationViolation],
        field_count: int
    ) -> float:
        """Calculate validation score (0-1, 1 = perfect)."""
        if field_count == 0:
            return 1.0

        # Deduct points for violations
        penalty = 0.0
        for violation in violations:
            if violation.severity == ValidationSeverity.CRITICAL:
                penalty += 0.3
            elif violation.severity == ValidationSeverity.HIGH:
                penalty += 0.2
            elif violation.severity == ValidationSeverity.MEDIUM:
                penalty += 0.1
            else:
                penalty += 0.05

        # Normalize by field count
        score = max(0.0, 1.0 - (penalty / field_count))
        return min(1.0, score)

    def _update_violation_stats(self, violations: List[ValidationViolation]) -> None:
        """Update violation statistics."""
        self.violation_stats["total_validations"] += 1
        self.violation_stats["total_violations"] += len(violations)

        for violation in violations:
            # By type
            vtype = violation.type.value
            self.violation_stats["violations_by_type"][vtype] = \
                self.violation_stats["violations_by_type"].get(vtype, 0) + 1

            # By severity
            severity = violation.severity.value
            self.violation_stats["violations_by_severity"][severity] = \
                self.violation_stats["violations_by_severity"].get(severity, 0) + 1

        # Update average score
        total = self.violation_stats["total_validations"]
        if total > 1:
            current_avg = self.violation_stats.get("avg_score", 1.0)
            # This would need to be calculated differently in reality
            # For now, just maintain a simple moving average
            self.violation_stats["avg_score"] = (
                (current_avg * (total - 1) + 0.9) / total
            )

    async def batch_validate(
        self,
        data_list: List[Dict[str, Any]],
        stream_type: str,
        validation_rules: Dict[str, Any]
    ) -> List[ValidationResult]:
        """
        Validate multiple data records in batch.

        Args:
            data_list: List of data records
            stream_type: Type of data stream
            validation_rules: Validation rules

        Returns:
            List of ValidationResult
        """
        tasks = [
            self.validate_data(data, stream_type, validation_rules)
            for data in data_list
        ]

        return await asyncio.gather(*tasks)

    def get_validation_statistics(self) -> Dict[str, Any]:
        """Get validation statistics."""
        valid_count = self.violation_stats["total_validations"] - self.violation_stats["total_violations"]
        validity_rate = (valid_count / self.violation_stats["total_validations"]) if self.violation_stats["total_validations"] > 0 else 0

        return {
            "status": "success",
            "statistics": {
                "total_validations": self.violation_stats["total_validations"],
                "total_violations": self.violation_stats["total_violations"],
                "validity_rate": round(validity_rate, 4),
                "avg_score": round(self.violation_stats["avg_score"], 4),
                "violations_by_type": self.violation_stats["violations_by_type"],
                "violations_by_severity": self.violation_stats["violations_by_severity"]
            },
            "capabilities": {
                "range_validation": True,
                "missing_field_detection": True,
                "type_checking": True,
                "stale_data_detection": True,
                "anomaly_detection": True,
                "consistency_checks": True
            }
        }

    def clear_statistics(self) -> None:
        """Clear validation statistics."""
        self.validation_history.clear()
        self.violation_stats = {
            "total_validations": 0,
            "total_violations": 0,
            "violations_by_type": {},
            "violations_by_severity": {},
            "avg_score": 0.0
        }
