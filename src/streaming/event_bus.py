"""
Event Bus - Task 15
Palm Plantation Intelligence System

Event-driven communication bus for real-time streaming data pipeline,
enabling decoupled component communication and event broadcasting.
"""

import asyncio
import time
from datetime import datetime
from typing import Dict, List, Optional, Any, Callable, Set
from dataclasses import dataclass, asdict
from enum import Enum
import json
import uuid


class EventType(Enum):
    """Event type enumeration."""
    TBS_PRODUCTION = "tbs_production"
    WEATHER_UPDATE = "weather_update"
    EQUIPMENT_STATUS = "equipment_status"
    QUALITY_CHECK = "quality_check"
    ALERT_TRIGGERED = "alert_triggered"
    INVENTORY_UPDATE = "inventory_update"
    MAINTENANCE_SCHEDULED = "maintenance_scheduled"
    SYSTEM_METRIC = "system_metric"
    USER_ACTION = "user_action"
    DATA_VALIDATION_FAILED = "data_validation_failed"


class EventPriority(Enum):
    """Event priority levels."""
    CRITICAL = 1
    HIGH = 2
    NORMAL = 3
    LOW = 4
    BACKGROUND = 5


@dataclass
class Event:
    """Event message."""
    event_id: str
    event_type: EventType
    data: Dict[str, Any]
    timestamp: datetime
    source: str
    priority: EventPriority = EventPriority.NORMAL
    correlation_id: Optional[str] = None
    metadata: Dict[str, Any] = None

    def to_dict(self) -> Dict[str, Any]:
        result = asdict(self)
        result['event_type'] = self.event_type.value
        result['priority'] = self.priority.value
        result['timestamp'] = self.timestamp.isoformat()
        return result

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Event':
        """Create Event from dictionary."""
        return cls(
            event_id=data['event_id'],
            event_type=EventType(data['event_type']),
            data=data['data'],
            timestamp=datetime.fromisoformat(data['timestamp']),
            source=data['source'],
            priority=EventPriority(data['priority']),
            correlation_id=data.get('correlation_id'),
            metadata=data.get('metadata')
        )


@dataclass
class Subscription:
    """Event subscription."""
    subscription_id: str
    event_type: EventType
    callback: Callable
    filter_func: Optional[Callable[[Event], bool]] = None
    priority: EventPriority = EventPriority.NORMAL
    created_at: datetime = None

    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()

    def matches(self, event: Event) -> bool:
        """Check if subscription matches event."""
        if event.event_type != self.event_type:
            return False

        if event.priority.value < self.priority.value:
            return False

        if self.filter_func and not self.filter_func(event):
            return False

        return True


class EventBus:
    """
    Event-driven communication bus for streaming pipeline.

    Features:
    - Pub/Sub pattern
    - Event filtering
    - Priority-based delivery
    - Async/Sync subscribers
    - Event correlation
    - Dead letter queue for failed events
    """

    def __init__(self):
        """Initialize event bus."""
        self.subscriptions: Dict[str, List[Subscription]] = {}
        self.event_history: List[Event] = []
        self.dead_letter_queue: List[Event] = []
        self.stats = {
            "events_published": 0,
            "events_delivered": 0,
            "events_failed": 0,
            "active_subscriptions": 0,
            "subscribers_by_type": {},
            "avg_delivery_time_ms": 0.0
        }

        # Initialize all event types
        for event_type in EventType:
            self.subscriptions[event_type.value] = []

    def subscribe(
        self,
        event_type: EventType,
        callback: Callable,
        filter_func: Optional[Callable[[Event], bool]] = None,
        priority: EventPriority = EventPriority.NORMAL
    ) -> str:
        """
        Subscribe to event type.

        Args:
            event_type: Type of events to subscribe to
            callback: Function to call when event is published
            filter_func: Optional filter function
            priority: Subscription priority

        Returns:
            Subscription ID
        """
        subscription_id = str(uuid.uuid4())

        subscription = Subscription(
            subscription_id=subscription_id,
            event_type=event_type,
            callback=callback,
            filter_func=filter_func,
            priority=priority
        )

        self.subscriptions[event_type.value].append(subscription)
        self.stats["active_subscriptions"] += 1

        # Update type statistics
        etype = event_type.value
        self.stats["subscribers_by_type"][etype] = \
            self.stats["subscribers_by_type"].get(etype, 0) + 1

        return subscription_id

    def unsubscribe(self, subscription_id: str) -> bool:
        """
        Unsubscribe from event type.

        Args:
            subscription_id: Subscription ID to remove

        Returns:
            True if removed, False if not found
        """
        for event_type, subs in self.subscriptions.items():
            for sub in subs:
                if sub.subscription_id == subscription_id:
                    subs.remove(sub)
                    self.stats["active_subscriptions"] -= 1

                    # Update type statistics
                    self.stats["subscribers_by_type"][event_type] = \
                        max(0, self.stats["subscribers_by_type"].get(event_type, 0) - 1)

                    return True
        return False

    async def publish(
        self,
        event: Event,
        correlation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Publish event to subscribers.

        Args:
            event: Event to publish
            correlation_id: Optional correlation ID

        Returns:
            Publishing results
        """
        start_time = time.time()

        # Set correlation ID
        if not event.correlation_id:
            event.correlation_id = correlation_id or str(uuid.uuid4())

        # Add to history
        self.event_history.append(event)
        if len(self.event_history) > 10000:  # Keep last 10k events
            self.event_history = self.event_history[-10000:]

        # Get matching subscriptions
        subs = self.subscriptions.get(event.event_type.value, [])
        if not subs:
            self.stats["events_published"] += 1
            return {
                "status": "published",
                "event_id": event.event_id,
                "subscribers_notified": 0,
                "delivery_time_ms": 0
            }

        # Sort subscribers by priority (higher priority first)
        subs.sort(key=lambda s: s.priority.value)

        # Notify subscribers
        delivered = 0
        failed = 0

        for subscription in subs:
            try:
                if subscription.matches(event):
                    # Call callback
                    if asyncio.iscoroutinefunction(subscription.callback):
                        await subscription.callback(event)
                    else:
                        subscription.callback(event)

                    delivered += 1
            except Exception as e:
                failed += 1
                # Add to dead letter queue
                self.dead_letter_queue.append(event)
                if len(self.dead_letter_queue) > 1000:  # Keep last 1k failed events
                    self.dead_letter_queue = self.dead_letter_queue[-1000:]

        # Update statistics
        delivery_time = (time.time() - start_time) * 1000
        self._update_delivery_stats(delivery_time, delivered, failed)

        self.stats["events_published"] += 1
        self.stats["events_delivered"] += delivered
        self.stats["events_failed"] += failed

        return {
            "status": "published",
            "event_id": event.event_id,
            "event_type": event.event_type.value,
            "subscribers_notified": delivered,
            "delivery_failures": failed,
            "delivery_time_ms": round(delivery_time, 2)
        }

    def _update_delivery_stats(
        self,
        delivery_time: float,
        delivered: int,
        failed: int
    ) -> None:
        """Update delivery statistics."""
        total = delivered + failed
        if total > 0:
            current_avg = self.stats["avg_delivery_time_ms"]
            count = self.stats["events_published"]
            self.stats["avg_delivery_time_ms"] = (
                (current_avg * (count - 1) + delivery_time) / count
            )

    async def publish_batch(
        self,
        events: List[Event]
    ) -> Dict[str, Any]:
        """
        Publish multiple events in batch.

        Args:
            events: List of events to publish

        Returns:
            Batch publishing results
        """
        results = []
        total_delivered = 0
        total_failed = 0

        for event in events:
            result = await self.publish(event)
            total_delivered += result["subscribers_notified"]
            total_failed += result["delivery_failures"]
            results.append(result)

        return {
            "status": "batch_published",
            "events_count": len(events),
            "total_delivered": total_delivered,
            "total_failed": total_failed,
            "results": results
        }

    async def request_response(
        self,
        request_event: Event,
        response_event_type: EventType,
        timeout: float = 5.0
    ) -> Optional[Event]:
        """
        Send request and wait for response.

        Args:
            request_event: Request event
            response_event_type: Expected response event type
            timeout: Timeout in seconds

        Returns:
            Response event or None if timeout
        """
        response_future = asyncio.Future()

        def response_handler(event: Event):
            if event.correlation_id == request_event.correlation_id:
                response_future.set_result(event)

        # Subscribe temporarily
        subscription_id = self.subscribe(
            response_event_type,
            response_handler,
            priority=EventPriority.HIGH
        )

        try:
            # Send request
            await self.publish(request_event)

            # Wait for response with timeout
            try:
                response = await asyncio.wait_for(response_future, timeout=timeout)
                return response
            except asyncio.TimeoutError:
                return None
        finally:
            # Clean up subscription
            self.unsubscribe(subscription_id)

    async def stream_events(
        self,
        event_type: EventType,
        buffer_size: int = 100
    ) -> asyncio.Queue:
        """
        Create event stream for a specific event type.

        Args:
            event_type: Event type to stream
            buffer_size: Buffer size for the queue

        Returns:
            Async queue with events
        """
        queue = asyncio.Queue(maxsize=buffer_size)

        async def event_handler(event: Event):
            try:
                queue.put_nowait(event)
            except asyncio.QueueFull:
                # Remove oldest event
                try:
                    queue.get_nowait()
                    queue.put_nowait(event)
                except:
                    pass

        self.subscribe(event_type, event_handler, priority=EventPriority.HIGH)

        return queue

    def get_event_history(
        self,
        event_type: Optional[EventType] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Get event history.

        Args:
            event_type: Optional event type filter
            limit: Maximum number of events to return

        Returns:
            List of events
        """
        events = self.event_history

        if event_type:
            events = [e for e in events if e.event_type == event_type]

        # Return most recent first
        events = sorted(events, key=lambda e: e.timestamp, reverse=True)

        return [event.to_dict() for event in events[:limit]]

    def get_dead_letter_queue(self, limit: int = 50) -> List[Dict[str, Any]]:
        """
        Get dead letter queue (failed events).

        Args:
            limit: Maximum number of events to return

        Returns:
            List of failed events
        """
        return [event.to_dict() for event in self.dead_letter_queue[-limit:]]

    def get_event_bus_statistics(self) -> Dict[str, Any]:
        """Get event bus statistics."""
        active_alerts = len([e for e in self.event_history if e.event_type == EventType.ALERT_TRIGGERED])
        active_subs = len([s for subs in self.subscriptions.values() for s in subs])

        return {
            "status": "success",
            "statistics": {
                "events_published": self.stats["events_published"],
                "events_delivered": self.stats["events_delivered"],
                "events_failed": self.stats["events_failed"],
                "active_subscriptions": active_subs,
                "subscribers_by_type": self.stats["subscribers_by_type"],
                "avg_delivery_time_ms": round(self.stats["avg_delivery_time_ms"], 2),
                "delivery_success_rate": (
                    self.stats["events_delivered"] /
                    max(1, self.stats["events_delivered"] + self.stats["events_failed"])
                ),
                "dead_letter_queue_size": len(self.dead_letter_queue),
                "event_history_size": len(self.event_history)
            },
            "capabilities": {
                "pub_sub": True,
                "event_filtering": True,
                "priority_delivery": True,
                "request_response": True,
                "event_streaming": True,
                "batch_publishing": True,
                "dead_letter_queue": True
            }
        }

    def clear_history(self) -> None:
        """Clear event history and dead letter queue."""
        self.event_history.clear()
        self.dead_letter_queue.clear()
        self.stats = {
            "events_published": 0,
            "events_delivered": 0,
            "events_failed": 0,
            "active_subscriptions": 0,
            "subscribers_by_type": {},
            "avg_delivery_time_ms": 0.0
        }
