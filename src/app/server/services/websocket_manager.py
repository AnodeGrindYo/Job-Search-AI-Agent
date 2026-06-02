from __future__ import annotations

import asyncio
import datetime as dt
import json
from dataclasses import dataclass, field
from threading import RLock
from typing import Any

from fastapi import WebSocket

from app.server.services.event_bus import EventMessage
from app.server.websocket.events import EventChannel


@dataclass
class ConnectionSession:
    websocket: WebSocket
    user_id: int
    loop: asyncio.AbstractEventLoop
    sender_task: asyncio.Task[None]
    queue: asyncio.Queue[dict[str, Any]] = field(default_factory=asyncio.Queue)
    channels: set[str] = field(default_factory=set)


class WebSocketManager:
    def __init__(self) -> None:
        self._sessions: dict[int, ConnectionSession] = {}
        self._lock = RLock()

    async def connect(self, websocket: WebSocket, *, user_id: int) -> None:
        await websocket.accept()
        loop = asyncio.get_running_loop()
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
        sender_task = asyncio.create_task(self._sender_loop(websocket, queue))
        session = ConnectionSession(
            websocket=websocket,
            user_id=user_id,
            loop=loop,
            sender_task=sender_task,
            queue=queue,
        )
        with self._lock:
            self._sessions[id(websocket)] = session

    async def disconnect(self, websocket: WebSocket) -> None:
        session = self._get_session(websocket)
        if session is None:
            return
        session.sender_task.cancel()
        try:
            await session.sender_task
        except asyncio.CancelledError:
            pass

    async def send_payload(self, websocket: WebSocket, payload: dict[str, Any]) -> None:
        session = self._require_session(websocket)
        await session.queue.put(payload)

    async def subscribe(self, websocket: WebSocket, channels: list[str]) -> list[str]:
        normalized = self._normalize_channels(channels)
        session = self._require_session(websocket)
        session.channels = set(normalized)
        return normalized

    async def unsubscribe(self, websocket: WebSocket, channels: list[str]) -> list[str]:
        normalized = self._normalize_channels(channels)
        session = self._require_session(websocket)
        for channel in normalized:
            session.channels.discard(channel)
        return sorted(session.channels)

    def handle_event(self, message: EventMessage) -> None:
        payload = self._event_payload(message)
        with self._lock:
            sessions = [
                session
                for session in self._sessions.values()
                if message.channel in session.channels
                and self._message_matches_session(message, session)
            ]

        for session in sessions:
            self._enqueue_threadsafe(session, payload)

    def connection_count(self) -> int:
        with self._lock:
            return len(self._sessions)

    @staticmethod
    def _normalize_channels(channels: list[str]) -> list[str]:
        valid_channels = {channel.value for channel in EventChannel}
        normalized = sorted({channel for channel in channels if isinstance(channel, str)})
        invalid = [channel for channel in normalized if channel not in valid_channels]
        if invalid:
            raise ValueError(f"Unsupported channel(s): {', '.join(invalid)}")
        return normalized

    def _get_session(self, websocket: WebSocket) -> ConnectionSession | None:
        with self._lock:
            return self._sessions.pop(id(websocket), None)

    def _require_session(self, websocket: WebSocket) -> ConnectionSession:
        with self._lock:
            session = self._sessions.get(id(websocket))
        if session is None:
            raise RuntimeError("WebSocket session is not registered")
        return session

    @staticmethod
    async def _sender_loop(
        websocket: WebSocket,
        queue: asyncio.Queue[dict[str, Any]],
    ) -> None:
        while True:
            payload = await queue.get()
            await websocket.send_json(payload)

    @staticmethod
    def _enqueue_threadsafe(
        session: ConnectionSession,
        payload: dict[str, Any],
    ) -> None:
        def _put() -> None:
            session.queue.put_nowait(payload)

        session.loop.call_soon_threadsafe(_put)

    @staticmethod
    def _event_payload(message: EventMessage) -> dict[str, Any]:
        return {
            "type": message.event_type.value,
            "timestamp": dt.datetime.now(dt.timezone.utc).isoformat(),
            "data": dict(message.data),
        }

    @staticmethod
    def _message_matches_session(
        message: EventMessage,
        session: ConnectionSession,
    ) -> bool:
        event_user_id = message.data.get("user_id")
        if event_user_id is None:
            return True
        try:
            return int(event_user_id) == session.user_id
        except (TypeError, ValueError):
            return False


def websocket_message(message_type: str, data: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": message_type,
        "timestamp": dt.datetime.now(dt.timezone.utc).isoformat(),
        "data": data,
    }
