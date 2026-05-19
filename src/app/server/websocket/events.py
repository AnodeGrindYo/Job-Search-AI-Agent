from __future__ import annotations

from enum import Enum


class EventChannel(str, Enum):
    WORKFLOW = "workflow"
    DISCOVERY = "discovery"
    INTELLIGENCE = "intelligence"
    APPLICATIONS = "applications"
    INTERVIEWS = "interviews"
    LEARNING = "learning"
    GAME = "game"


class EventType(str, Enum):
    # Workflow
    CYCLE_STARTED = "cycle.started"
    CYCLE_COMPLETED = "cycle.completed"
    STEP_STARTED = "step.started"
    STEP_COMPLETED = "step.completed"
    STEP_FAILED = "step.failed"

    # Discovery
    SOURCE_DISCOVERED = "source.discovered"
    SOURCE_CRAWLED = "source.crawled"
    OPENING_FOUND = "opening.found"
    COMPANY_DISCOVERED = "company.discovered"

    # Intelligence
    LLM_CALL_STARTED = "llm.call.started"
    LLM_CALL_COMPLETED = "llm.call.completed"
    INTELLIGENCE_BUILT = "intelligence.built"
    LETTER_GENERATED = "letter.generated"

    # Application machine
    OPENING_QUALIFIED = "opening.qualified"
    CV_GENERATED = "cv.generated"
    APPLICATION_GENERATED = "application.generated"
    APPLICATION_SENT = "application.sent"
    APPLICATION_RESPONSE = "application.response"
    FOLLOWUP_SENT = "followup.sent"
    FORM_FILLED = "form.filled"
    FORM_FILL_FAILED = "form.fill.failed"

    # Interview coaching
    INTERVIEW_SCHEDULED = "interview.scheduled"
    INTERVIEW_SIMULATION_STARTED = "interview.simulation.started"
    INTERVIEW_FEEDBACK_READY = "interview.feedback.ready"

    # Self-learning
    LEARNING_FEEDBACK_RECORDED = "learning.feedback.recorded"
    NEW_FORM_LEARNED = "learning.form.learned"

    # User actions
    APPLICATION_UPDATED = "application.updated"
    PRIORITY_CHANGED = "priority.changed"

    # Game projections (Godot-facing, stable)
    GAME_STATE_CHANGED = "game.state.changed"
    GAME_SCAN_STARTED = "game.scan.started"
    GAME_SCAN_COMPLETED = "game.scan.completed"
    GAME_OPPORTUNITY_FOUND = "game.opportunity.found"
    GAME_DRAFT_CREATED = "game.draft.created"
    GAME_APPLICATION_STATUS_CHANGED = "game.application.status_changed"
    GAME_MACHINE_DEGRADED = "game.machine.degraded"


EVENT_CHANNEL_BY_TYPE: dict[EventType, EventChannel] = {
    EventType.CYCLE_STARTED: EventChannel.WORKFLOW,
    EventType.CYCLE_COMPLETED: EventChannel.WORKFLOW,
    EventType.STEP_STARTED: EventChannel.WORKFLOW,
    EventType.STEP_COMPLETED: EventChannel.WORKFLOW,
    EventType.STEP_FAILED: EventChannel.WORKFLOW,
    EventType.SOURCE_DISCOVERED: EventChannel.DISCOVERY,
    EventType.SOURCE_CRAWLED: EventChannel.DISCOVERY,
    EventType.OPENING_FOUND: EventChannel.DISCOVERY,
    EventType.COMPANY_DISCOVERED: EventChannel.DISCOVERY,
    EventType.LLM_CALL_STARTED: EventChannel.INTELLIGENCE,
    EventType.LLM_CALL_COMPLETED: EventChannel.INTELLIGENCE,
    EventType.INTELLIGENCE_BUILT: EventChannel.INTELLIGENCE,
    EventType.LETTER_GENERATED: EventChannel.INTELLIGENCE,
    EventType.OPENING_QUALIFIED: EventChannel.APPLICATIONS,
    EventType.CV_GENERATED: EventChannel.APPLICATIONS,
    EventType.APPLICATION_GENERATED: EventChannel.APPLICATIONS,
    EventType.APPLICATION_SENT: EventChannel.APPLICATIONS,
    EventType.APPLICATION_RESPONSE: EventChannel.APPLICATIONS,
    EventType.FOLLOWUP_SENT: EventChannel.APPLICATIONS,
    EventType.FORM_FILLED: EventChannel.APPLICATIONS,
    EventType.FORM_FILL_FAILED: EventChannel.APPLICATIONS,
    EventType.INTERVIEW_SCHEDULED: EventChannel.INTERVIEWS,
    EventType.INTERVIEW_SIMULATION_STARTED: EventChannel.INTERVIEWS,
    EventType.INTERVIEW_FEEDBACK_READY: EventChannel.INTERVIEWS,
    EventType.LEARNING_FEEDBACK_RECORDED: EventChannel.LEARNING,
    EventType.NEW_FORM_LEARNED: EventChannel.LEARNING,
    EventType.APPLICATION_UPDATED: EventChannel.APPLICATIONS,
    EventType.PRIORITY_CHANGED: EventChannel.APPLICATIONS,
    EventType.GAME_STATE_CHANGED: EventChannel.GAME,
    EventType.GAME_SCAN_STARTED: EventChannel.GAME,
    EventType.GAME_SCAN_COMPLETED: EventChannel.GAME,
    EventType.GAME_OPPORTUNITY_FOUND: EventChannel.GAME,
    EventType.GAME_DRAFT_CREATED: EventChannel.GAME,
    EventType.GAME_APPLICATION_STATUS_CHANGED: EventChannel.GAME,
    EventType.GAME_MACHINE_DEGRADED: EventChannel.GAME,
}


def event_channel_for_type(event_type: EventType) -> EventChannel:
    return EVENT_CHANNEL_BY_TYPE[event_type]
