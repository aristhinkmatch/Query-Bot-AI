"""
Alert Processor - Task 15
Palm Plantation Intelligence System

Real-time alert processing and notification system for streaming data pipeline,
including multi-channel delivery and intelligent alert personalization.
"""

import asyncio
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass, asdict
from enum import Enum
import json


class AlertSeverity(Enum):
    """Alert severity levels."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class AlertType(Enum):
    """Alert types."""
    EQUIPMENT = "equipment"
    PRODUCTION = "production"
    QUALITY = "quality"
    SAFETY = "safety"
    ENVIRONMENTAL = "environmental"
    MAINTENANCE = "maintenance"
    SYSTEM = "system"
    WEATHER = "weather"


class NotificationChannel(Enum):
    """Notification channels."""
    SMS = "sms"
    EMAIL = "email"
    WHATSAPP = "whatsapp"
    DASHBOARD = "dashboard"
    VOICE = "voice"
    WEBHOOK = "webhook"
    MOBILE_PUSH = "mobile_push"


@dataclass
class Alert:
    """Alert message."""
    alert_id: str
    type: AlertType
    severity: AlertSeverity
    title: str
    message: str
    source: str
    data: Dict[str, Any]
    timestamp: datetime
    acknowledged: bool = False
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[datetime] = None
    resolved: bool = False
    resolved_by: Optional[str] = None
    resolved_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        result = asdict(self)
        result['type'] = self.type.value
        result['severity'] = self.severity.value
        result['timestamp'] = self.timestamp.isoformat()
        if self.acknowledged_at:
            result['acknowledged_at'] = self.acknowledged_at.isoformat()
        if self.resolved_at:
            result['resolved_at'] = self.resolved_at.isoformat()
        return result


@dataclass
class Notification:
    """Notification message for a specific channel."""
    channel: NotificationChannel
    recipient: str
    subject: str
    body: str
    metadata: Dict[str, Any]
    sent_at: datetime
    status: str  # sent, failed, pending
    error_message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        result = asdict(self)
        result['channel'] = self.channel.value
        result['sent_at'] = self.sent_at.isoformat()
        return result


@dataclass
class RecipientConfig:
    """Alert recipient configuration."""
    user_id: str
    name: str
    role: str
    channels: List[NotificationChannel]
    severity_preferences: Dict[AlertSeverity, bool]
    language: str = "id"
    contact_info: Dict[str, str]

    def to_dict(self) -> Dict[str, Any]:
        result = asdict(self)
        result['type'] = self.type.value if hasattr(self.type, 'value') else str(self.type)
        result['channels'] = [c.value for c in self.channels]
        result['severity_preferences'] = {k.value: v for k, v in self.severity_preferences.items()}
        return result


class AlertProcessor:
    """
    Real-time alert processing and notification system.

    Features:
    - Multi-channel notifications (SMS, email, WhatsApp, voice, dashboard)
    - Severity-based routing
    - Alert personalization
    - Escalation rules
    - Acknowledgment tracking
    - Cooldown periods
    """

    def __init__(self):
        """Initialize alert processor."""
        self.active_alerts: Dict[str, Alert] = {}
        self.notification_history: List[Notification] = []
        self.recipient_configs: Dict[str, RecipientConfig] = {}
        self.alert_cooldowns: Dict[str, datetime] = {}
        self.escalation_rules = self._load_escalation_rules()
        self.stats = {
            "total_alerts": 0,
            "alerts_by_severity": {},
            "alerts_by_type": {},
            "notifications_sent": 0,
            "notifications_failed": 0,
            "acknowledgment_rate": 0.0
        }

        # Initialize default recipients
        self._initialize_default_recipients()

    def _load_escalation_rules(self) -> Dict[str, Any]:
        """Load alert escalation rules."""
        return {
            "immediate": {
                "critical": ["shift_supervisor", "mill_manager", "maintenance_head"],
                "high": ["shift_supervisor", "department_head"]
            },
            "15_min": {
                "high": ["mill_manager"],
                "medium": ["shift_supervisor"]
            },
            "1_hour": {
                "medium": ["department_head"],
                "low": ["operator"]
            },
            "4_hours": {
                "low": ["operator"]
            }
        }

    def _initialize_default_recipients(self) -> None:
        """Initialize default alert recipients."""
        # Mill Manager
        self.recipient_configs["mill_manager"] = RecipientConfig(
            user_id="mill_manager",
            name="Mill Manager",
            role="management",
            channels=[NotificationChannel.SMS, NotificationChannel.EMAIL, NotificationChannel.DASHBOARD],
            severity_preferences={
                AlertSeverity.CRITICAL: True,
                AlertSeverity.HIGH: True,
                AlertSeverity.MEDIUM: True,
                AlertSeverity.LOW: False,
                AlertSeverity.INFO: False
            },
            language="id",
            contact_info={
                "phone": "+628123456789",
                "email": "mill.manager@plantation.com"
            }
        )

        # Shift Supervisor
        self.recipient_configs["shift_supervisor"] = RecipientConfig(
            user_id="shift_supervisor",
            name="Shift Supervisor",
            role="supervisor",
            channels=[NotificationChannel.WHATSAPP, NotificationChannel.VOICE, NotificationChannel.DASHBOARD],
            severity_preferences={
                AlertSeverity.CRITICAL: True,
                AlertSeverity.HIGH: True,
                AlertSeverity.MEDIUM: True,
                AlertSeverity.LOW: True,
                AlertSeverity.INFO: False
            },
            language="id",
            contact_info={
                "phone": "+628123456790",
                "whatsapp": "+628123456790"
            }
        )

        # Equipment Operator
        self.recipient_configs["equipment_operator"] = RecipientConfig(
            user_id="equipment_operator",
            name="Equipment Operator",
            role="operator",
            channels=[NotificationChannel.DASHBOARD, NotificationChannel.MOBILE_PUSH],
            severity_preferences={
                AlertSeverity.CRITICAL: True,
                AlertSeverity.HIGH: True,
                AlertSeverity.MEDIUM: True,
                AlertSeverity.LOW: True,
                AlertSeverity.INFO: True
            },
            language="id",
            contact_info={
                "device_id": "tablet_001"
            }
        )

        # Maintenance Head
        self.recipient_configs["maintenance_head"] = RecipientConfig(
            user_id="maintenance_head",
            name="Maintenance Head",
            role="maintenance",
            channels=[NotificationChannel.EMAIL, NotificationChannel.SMS, NotificationChannel.DASHBOARD],
            severity_preferences={
                AlertSeverity.CRITICAL: True,
                AlertSeverity.HIGH: True,
                AlertSeverity.MEDIUM: True,
                AlertSeverity.LOW: False,
                AlertSeverity.INFO: False
            },
            language="id",
            contact_info={
                "phone": "+628123456791",
                "email": "maintenance@plantation.com"
            }
        )

    async def process_alert(self, alert: Alert) -> Dict[str, Any]:
        """
        Process and send alert notification.

        Args:
            alert: Alert to process

        Returns:
            Dictionary with processing results
        """
        start_time = time.time()

        # Check cooldown
        cooldown_key = f"{alert.type.value}:{alert.source}"
        if cooldown_key in self.alert_cooldowns:
            time_since_last = (datetime.now() - self.alert_cooldowns[cooldown_key]).total_seconds()
            min_cooldown = self._get_cooldown_period(alert.severity)
            if time_since_last < min_cooldown:
                return {
                    "status": "suppressed",
                    "reason": "cooldown_active",
                    "next_alert_after": min_cooldown - time_since_last
                }

        # Check if similar alert exists
        duplicate = self._find_duplicate_alert(alert)
        if duplicate and not duplicate.resolved:
            return {
                "status": "duplicate",
                "existing_alert_id": duplicate.alert_id
            }

        # Store alert
        self.active_alerts[alert.alert_id] = alert
        self.stats["total_alerts"] += 1

        # Update statistics
        self.stats["alerts_by_severity"][alert.severity.value] = \
            self.stats["alerts_by_severity"].get(alert.severity.value, 0) + 1
        self.stats["alerts_by_type"][alert.type.value] = \
            self.stats["alerts_by_type"].get(alert.type.value, 0) + 1

        # Get recipients
        recipients = self._get_alert_recipients(alert)

        # Generate personalized messages
        personalized_messages = await self._generate_personalized_messages(alert, recipients)

        # Send notifications
        notifications = await self._send_notifications(alert, recipients, personalized_messages)

        # Set cooldown
        self.alert_cooldowns[cooldown_key] = datetime.now()

        processing_time = time.time() - start_time

        return {
            "status": "processed",
            "alert_id": alert.alert_id,
            "recipients": len(recipients),
            "notifications_sent": sum(1 for n in notifications if n.status == "sent"),
            "notifications_failed": sum(1 for n in notifications if n.status == "failed"),
            "processing_time_ms": round(processing_time * 1000, 2)
        }

    def _find_duplicate_alert(self, alert: Alert) -> Optional[Alert]:
        """Find duplicate alert in active alerts."""
        for existing_alert in self.active_alerts.values():
            if (existing_alert.type == alert.type and
                existing_alert.source == alert.source and
                existing_alert.severity == alert.severity and
                not existing_alert.resolved and
                (datetime.now() - existing_alert.timestamp).total_seconds() < 3600):  # 1 hour window
                return existing_alert
        return None

    def _get_cooldown_period(self, severity: AlertSeverity) -> int:
        """Get cooldown period for severity (seconds)."""
        cooldown_map = {
            AlertSeverity.CRITICAL: 300,  # 5 minutes
            AlertSeverity.HIGH: 600,      # 10 minutes
            AlertSeverity.MEDIUM: 1800,   # 30 minutes
            AlertSeverity.LOW: 3600,      # 1 hour
            AlertSeverity.INFO: 7200      # 2 hours
        }
        return cooldown_map.get(severity, 1800)

    def _get_alert_recipients(self, alert: Alert) -> List[RecipientConfig]:
        """Get recipients for an alert based on severity and type."""
        recipients = []

        # Add default recipients based on severity
        for role in self.escalation_rules["immediate"].get(alert.severity.value, []):
            for config in self.recipient_configs.values():
                if config.role == role and self._should_notify(config, alert):
                    recipients.append(config)

        # Add type-specific recipients
        type_recipients = self._get_type_specific_recipients(alert)
        for config in type_recipients:
            if config not in recipients and self._should_notify(config, alert):
                recipients.append(config)

        return recipients

    def _get_type_specific_recipients(self, alert: Alert) -> List[RecipientConfig]:
        """Get type-specific recipients."""
        type_role_map = {
            AlertType.EQUIPMENT: ["maintenance_head", "equipment_operator"],
            AlertType.PRODUCTION: ["shift_supervisor", "mill_manager"],
            AlertType.QUALITY: ["quality_manager", "shift_supervisor"],
            AlertType.SAFETY: ["safety_officer", "mill_manager"],
            AlertType.MAINTENANCE: ["maintenance_head"]
        }

        recipients = []
        for role in type_role_map.get(alert.type, []):
            for config in self.recipient_configs.values():
                if config.user_id == role:
                    recipients.append(config)

        return recipients

    def _should_notify(self, config: RecipientConfig, alert: Alert) -> bool:
        """Check if recipient should be notified for this alert."""
        return config.severity_preferences.get(alert.severity, False)

    async def _generate_personalized_messages(
        self,
        alert: Alert,
        recipients: List[RecipientConfig]
    ) -> Dict[str, Dict[NotificationChannel, str]]:
        """Generate personalized messages for each recipient."""
        messages = {}

        for recipient in recipients:
            # Simulate LLM-based message generation
            await asyncio.sleep(0.01)

            channel_messages = {}

            for channel in recipient.channels:
                if channel == NotificationChannel.SMS:
                    message = f"[ALERT] {alert.title}\n{alert.message[:100]}..."
                elif channel == NotificationChannel.EMAIL:
                    subject = f"[{alert.severity.value.upper()}] {alert.title}"
                    body = f"""
                    Alert: {alert.title}
                    Severity: {alert.severity.value}
                    Type: {alert.type.value}
                    Source: {alert.source}
                    Time: {alert.timestamp.isoformat()}

                    {alert.message}

                    Data: {json.dumps(alert.data, indent=2)}
                    """
                    channel_messages[channel] = {"subject": subject, "body": body}
                elif channel == NotificationChannel.WHATSAPP:
                    message = f"🚨 {alert.title}\n{alert.message}\n\n{alert.source}"
                    channel_messages[channel] = {"body": message}
                elif channel == NotificationChannel.VOICE:
                    message = f"Alert. {alert.title}. {alert.message}. Source: {alert.source}."
                    channel_messages[channel] = {"body": message}
                elif channel == NotificationChannel.DASHBOARD:
                    message = json.dumps(alert.to_dict())
                    channel_messages[channel] = {"body": message}
                else:
                    message = alert.message
                    channel_messages[channel] = {"body": message}

            messages[recipient.user_id] = channel_messages

        return messages

    async def _send_notifications(
        self,
        alert: Alert,
        recipients: List[RecipientConfig],
        messages: Dict[str, Dict[NotificationChannel, str]]
    ) -> List[Notification]:
        """Send notifications to all recipients."""
        notifications = []

        for recipient in recipients:
            recipient_messages = messages.get(recipient.user_id, {})

            for channel in recipient.channels:
                if channel not in recipient_messages:
                    continue

                message_data = recipient_messages[channel]

                # Simulate notification sending
                await asyncio.sleep(0.01)

                # Create notification record
                notification = Notification(
                    channel=channel,
                    recipient=recipient.user_id,
                    subject=message_data.get("subject", alert.title),
                    body=message_data.get("body", alert.message),
                    metadata={
                        "alert_id": alert.alert_id,
                        "severity": alert.severity.value,
                        "type": alert.type.value,
                        "recipient_role": recipient.role,
                        "language": recipient.language
                    },
                    sent_at=datetime.now(),
                    status="sent"  # Simulate success
                )

                notifications.append(notification)
                self.notification_history.append(notification)

                # Update statistics
                if notification.status == "sent":
                    self.stats["notifications_sent"] += 1
                else:
                    self.stats["notifications_failed"] += 1

        return notifications

    async def acknowledge_alert(
        self,
        alert_id: str,
        user_id: str
    ) -> Dict[str, Any]:
        """
        Acknowledge an alert.

        Args:
            alert_id: Alert ID
            user_id: User acknowledging

        Returns:
            Acknowledgment result
        """
        if alert_id not in self.active_alerts:
            return {
                "status": "error",
                "error": "Alert not found"
            }

        alert = self.active_alerts[alert_id]
        alert.acknowledged = True
        alert.acknowledged_by = user_id
        alert.acknowledged_at = datetime.now()

        # Update acknowledgment rate
        acknowledged_count = sum(1 for a in self.active_alerts.values() if a.acknowledged)
        total_count = len(self.active_alerts)
        self.stats["acknowledgment_rate"] = acknowledged_count / total_count if total_count > 0 else 0

        return {
            "status": "acknowledged",
            "alert_id": alert_id,
            "acknowledged_by": user_id,
            "acknowledged_at": alert.acknowledged_at.isoformat()
        }

    async def resolve_alert(
        self,
        alert_id: str,
        user_id: str
    ) -> Dict[str, Any]:
        """
        Resolve an alert.

        Args:
            alert_id: Alert ID
            user_id: User resolving

        Returns:
            Resolution result
        """
        if alert_id not in self.active_alerts:
            return {
                "status": "error",
                "error": "Alert not found"
            }

        alert = self.active_alerts[alert_id]
        alert.resolved = True
        alert.resolved_by = user_id
        alert.resolved_at = datetime.now()

        return {
            "status": "resolved",
            "alert_id": alert_id,
            "resolved_by": user_id,
            "resolved_at": alert.resolved_at.isoformat()
        }

    async def get_active_alerts(
        self,
        severity: Optional[AlertSeverity] = None,
        alert_type: Optional[AlertType] = None
    ) -> List[Dict[str, Any]]:
        """
        Get active (unresolved) alerts.

        Args:
            severity: Filter by severity
            alert_type: Filter by type

        Returns:
            List of active alerts
        """
        alerts = [
            alert.to_dict()
            for alert in self.active_alerts.values()
            if not alert.resolved
        ]

        # Apply filters
        if severity:
            alerts = [a for a in alerts if a["severity"] == severity.value]

        if alert_type:
            alerts = [a for a in alerts if a["type"] == alert_type.value]

        return alerts

    async def get_alert_statistics(self) -> Dict[str, Any]:
        """Get alert statistics."""
        active_count = len([a for a in self.active_alerts.values() if not a.resolved])
        acknowledged_count = len([a for a in self.active_alerts.values() if a.acknowledged])

        return {
            "status": "success",
            "statistics": {
                "total_alerts": self.stats["total_alerts"],
                "active_alerts": active_count,
                "acknowledged_alerts": acknowledged_count,
                "resolved_alerts": self.stats["total_alerts"] - active_count,
                "acknowledgment_rate": round(self.stats["acknowledgment_rate"], 4),
                "alerts_by_severity": self.stats["alerts_by_severity"],
                "alerts_by_type": self.stats["alerts_by_type"],
                "notifications_sent": self.stats["notifications_sent"],
                "notifications_failed": self.stats["notifications_failed"],
                "notification_success_rate": (
                    self.stats["notifications_sent"] /
                    max(1, self.stats["notifications_sent"] + self.stats["notifications_failed"])
                )
            },
            "active_cooldowns": {
                key: (datetime.now() - timestamp).total_seconds()
                for key, timestamp in self.alert_cooldowns.items()
            }
        }

    async def clear_history(self) -> None:
        """Clear alert and notification history."""
        self.active_alerts.clear()
        self.notification_history.clear()
        self.alert_cooldowns.clear()
        self.stats = {
            "total_alerts": 0,
            "alerts_by_severity": {},
            "alerts_by_type": {},
            "notifications_sent": 0,
            "notifications_failed": 0,
            "acknowledgment_rate": 0.0
        }
