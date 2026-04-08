from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.server.services import WebSocketManager, websocket_message


router = APIRouter()


def _protocol_error(code: str, message: str) -> dict[str, Any]:
    return websocket_message(
        "error",
        {
            "code": code,
            "message": message,
        },
    )


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    manager: WebSocketManager = websocket.app.state.websocket_manager
    await manager.connect(websocket)
    await manager.send_payload(
        websocket,
        websocket_message("connection.ready", {"channels": []}),
    )

    try:
        while True:
            try:
                raw_message = await websocket.receive_text()
            except WebSocketDisconnect:
                break

            try:
                message = json.loads(raw_message)
            except json.JSONDecodeError:
                await manager.send_payload(
                    websocket,
                    _protocol_error("INVALID_JSON", "Message must be valid JSON"),
                )
                continue

            if not isinstance(message, dict):
                await manager.send_payload(
                    websocket,
                    _protocol_error("INVALID_MESSAGE", "Message must be a JSON object"),
                )
                continue

            message_type = message.get("type")
            channels = message.get("channels", [])

            if message_type == "subscribe":
                if not isinstance(channels, list):
                    await manager.send_payload(
                        websocket,
                        _protocol_error("INVALID_CHANNELS", "`channels` must be a JSON array"),
                    )
                    continue
                try:
                    subscribed = await manager.subscribe(websocket, channels)
                except ValueError as exc:
                    await manager.send_payload(
                        websocket,
                        _protocol_error("INVALID_CHANNELS", str(exc)),
                    )
                    continue
                await manager.send_payload(
                    websocket,
                    websocket_message("subscription.updated", {"channels": subscribed}),
                )
                continue

            if message_type == "unsubscribe":
                if not isinstance(channels, list):
                    await manager.send_payload(
                        websocket,
                        _protocol_error("INVALID_CHANNELS", "`channels` must be a JSON array"),
                    )
                    continue
                try:
                    remaining = await manager.unsubscribe(websocket, channels)
                except ValueError as exc:
                    await manager.send_payload(
                        websocket,
                        _protocol_error("INVALID_CHANNELS", str(exc)),
                    )
                    continue
                await manager.send_payload(
                    websocket,
                    websocket_message("subscription.updated", {"channels": remaining}),
                )
                continue

            await manager.send_payload(
                websocket,
                _protocol_error(
                    "UNKNOWN_MESSAGE_TYPE",
                    f"Unsupported message type: {message_type}",
                ),
            )
    finally:
        await manager.disconnect(websocket)
