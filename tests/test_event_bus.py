from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.server import create_app
from app.server.dependencies import get_event_bus
from app.server.services import EventBus, EventMessage
from app.server.websocket import EventChannel, EventType, event_channel_for_type


class EventBusTests(unittest.IsolatedAsyncioTestCase):
    async def test_emit_delivers_message_to_channel_subscribers(self) -> None:
        bus = EventBus()
        received: list[EventMessage] = []

        async def on_event(message: EventMessage) -> None:
            received.append(message)

        bus.subscribe(EventChannel.WORKFLOW, on_event)

        await bus.emit(EventType.CYCLE_STARTED, {"run_id": 42})

        self.assertEqual(len(received), 1)
        self.assertEqual(received[0].channel, EventChannel.WORKFLOW.value)
        self.assertEqual(received[0].event_type, EventType.CYCLE_STARTED)
        self.assertEqual(received[0].data, {"run_id": 42})

    async def test_unsubscribe_stops_future_deliveries(self) -> None:
        bus = EventBus()
        received: list[EventMessage] = []

        async def on_event(message: EventMessage) -> None:
            received.append(message)

        bus.subscribe(EventChannel.DISCOVERY, on_event)
        bus.unsubscribe(EventChannel.DISCOVERY, on_event)

        await bus.emit(EventType.OPENING_FOUND, {"opening_id": 7})

        self.assertEqual(received, [])
        self.assertEqual(bus.subscriber_count(EventChannel.DISCOVERY), 0)

    async def test_emit_notifies_multiple_subscribers(self) -> None:
        bus = EventBus()
        received_by_first: list[EventMessage] = []
        received_by_second: list[EventMessage] = []

        async def first_callback(message: EventMessage) -> None:
            received_by_first.append(message)

        def second_callback(message: EventMessage) -> None:
            received_by_second.append(message)

        bus.subscribe(EventChannel.APPLICATIONS, first_callback)
        bus.subscribe(EventChannel.APPLICATIONS, second_callback)

        await bus.emit(EventType.APPLICATION_SENT, {"application_id": 11})

        self.assertEqual(len(received_by_first), 1)
        self.assertEqual(len(received_by_second), 1)
        self.assertEqual(received_by_first[0].as_dict()["type"], "application.sent")

    def test_event_channel_mapping_covers_every_event_type(self) -> None:
        mapped = {event_type: event_channel_for_type(event_type) for event_type in EventType}

        self.assertEqual(mapped[EventType.CYCLE_STARTED], EventChannel.WORKFLOW)
        self.assertEqual(mapped[EventType.OPENING_FOUND], EventChannel.DISCOVERY)
        self.assertEqual(mapped[EventType.INTELLIGENCE_BUILT], EventChannel.INTELLIGENCE)
        self.assertEqual(mapped[EventType.APPLICATION_UPDATED], EventChannel.APPLICATIONS)
        self.assertEqual(mapped[EventType.INTERVIEW_FEEDBACK_READY], EventChannel.INTERVIEWS)
        self.assertEqual(mapped[EventType.NEW_FORM_LEARNED], EventChannel.LEARNING)
        self.assertEqual(len(mapped), len(EventType))


class EventBusAppIntegrationTests(unittest.TestCase):
    def test_create_app_bootstraps_event_bus_in_app_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(root_dir=Path(tmp))

        event_bus = app.state.event_bus

        self.assertIsInstance(event_bus, EventBus)

    def test_get_event_bus_returns_app_state_bus(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(root_dir=Path(tmp))

        request = type("RequestStub", (), {"app": app})()
        event_bus = get_event_bus(request)

        self.assertIs(event_bus, app.state.event_bus)


if __name__ == "__main__":
    unittest.main()
