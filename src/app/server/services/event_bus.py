from __future__ import annotations

from dataclasses import dataclass
from inspect import isawaitable
from threading import RLock
from typing import Any, Awaitable, Callable, Mapping

from app.server.websocket.events import EventChannel, EventType, event_channel_for_type

EventCallback = Callable[["EventMessage"], Awaitable[None] | None]


@dataclass(frozen=True, slots=True)
class EventMessage:
    channel: str
    event_type: EventType
    data: Mapping[str, Any]

    def as_dict(self) -> dict[str, Any]:
        return {
            "channel": self.channel,
            "type": self.event_type.value,
            "data": dict(self.data),
        }


class EventBus:
    def __init__(self) -> None:
        self._subscriptions: dict[str, set[EventCallback]] = {}
        self._lock = RLock()

    def subscribe(self, channel: str | EventChannel, callback: EventCallback) -> None:
        channel_name = self._normalize_channel(channel)
        with self._lock:
            callbacks = self._subscriptions.setdefault(channel_name, set())
            callbacks.add(callback)

    def unsubscribe(self, channel: str | EventChannel, callback: EventCallback) -> None:
        channel_name = self._normalize_channel(channel)
        with self._lock:
            callbacks = self._subscriptions.get(channel_name)
            if not callbacks:
                return
            callbacks.discard(callback)
            if not callbacks:
                self._subscriptions.pop(channel_name, None)

    def subscriber_count(self, channel: str | EventChannel) -> int:
        channel_name = self._normalize_channel(channel)
        with self._lock:
            return len(self._subscriptions.get(channel_name, set()))

    async def emit(
        self,
        event_type: EventType,
        data: Mapping[str, Any] | None = None,
    ) -> None:
        channel = event_channel_for_type(event_type)
        message = EventMessage(
            channel=channel.value,
            event_type=event_type,
            data=dict(data or {}),
        )
        with self._lock:
            subscribers = list(self._subscriptions.get(channel.value, set()))

        for callback in subscribers:
            result = callback(message)
            if isawaitable(result):
                await result

    @staticmethod
    def _normalize_channel(channel: str | EventChannel) -> str:
        if isinstance(channel, EventChannel):
            return channel.value
        return channel
