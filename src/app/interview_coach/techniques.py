"""Deterministic interview technique library."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


class InterviewTechniqueMissing(LookupError):
    """Raised when a requested interview technique does not exist."""


@dataclass(frozen=True)
class InterviewTechnique:
    id: str
    title: str
    category: str
    goal: str
    when_to_use: list[str]
    steps: list[str]
    usage_guidance: list[str]
    example_prompts: list[str]
    common_pitfalls: list[str]


_TECHNIQUES: tuple[InterviewTechnique, ...] = (
    InterviewTechnique(
        id="star",
        title="STAR answer structure",
        category="behavioral",
        goal="Turn experience into a concise situation, task, action, and result story.",
        when_to_use=[
            "behavioral questions",
            "impact questions",
            "conflict or ownership questions",
        ],
        steps=[
            "State the situation in one sentence.",
            "Clarify the task or responsibility you owned.",
            "Describe the concrete actions you took.",
            "Close with measurable result, learning, or business impact.",
        ],
        usage_guidance=[
            "Keep context shorter than action and result.",
            "Prefer a specific project over a generic capability claim.",
            "Tie the result back to the target role when possible.",
        ],
        example_prompts=[
            "Tell me about a difficult technical problem you solved.",
            "Give an example of a project where you had measurable impact.",
        ],
        common_pitfalls=[
            "Spending too long on background.",
            "Using 'we' without explaining your own contribution.",
            "Ending without a concrete result.",
        ],
    ),
    InterviewTechnique(
        id="storytelling",
        title="Storytelling arc",
        category="communication",
        goal="Make an answer memorable by showing stakes, turning point, and outcome.",
        when_to_use=[
            "motivation questions",
            "career narrative questions",
            "project walkthroughs",
        ],
        steps=[
            "Open with the problem or tension.",
            "Explain why it mattered.",
            "Describe the decision or turning point.",
            "End with outcome and what it says about your fit.",
        ],
        usage_guidance=[
            "Use one clear thread; do not list unrelated facts.",
            "Make the interviewer understand why the story mattered.",
            "Connect the ending to the company, role, or team need.",
        ],
        example_prompts=[
            "Walk me through your background.",
            "Why are you interested in this role now?",
        ],
        common_pitfalls=[
            "Chronological narration without a point.",
            "Over-dramatizing minor events.",
            "Not connecting the story to the role.",
        ],
    ),
    InterviewTechnique(
        id="mirroring",
        title="Mirroring and language alignment",
        category="rapport",
        goal="Align with the interviewer's priorities without pretending or overfitting.",
        when_to_use=[
            "exploratory recruiter calls",
            "manager interviews",
            "company motivation questions",
        ],
        steps=[
            "Listen for repeated words, constraints, and priorities.",
            "Reflect the priority back in your own words.",
            "Answer using one matching proof point.",
            "Ask a follow-up question to verify understanding.",
        ],
        usage_guidance=[
            "Mirror priorities, not personality.",
            "Use the company's wording only when it matches real evidence.",
            "Avoid forced agreement; ask clarifying questions when unsure.",
        ],
        example_prompts=[
            "What matters most for success in this team?",
            "How does this role contribute to the current roadmap?",
        ],
        common_pitfalls=[
            "Repeating the interviewer mechanically.",
            "Claiming experience you cannot evidence.",
            "Ignoring disagreement or uncertainty.",
        ],
    ),
    InterviewTechnique(
        id="stress_management",
        title="Stress reset loop",
        category="pressure",
        goal="Stay structured under pressure by slowing down, clarifying, and answering in layers.",
        when_to_use=[
            "unexpected questions",
            "technical pressure",
            "silence or challenge from the interviewer",
        ],
        steps=[
            "Pause and breathe before answering.",
            "Restate the question or ask for clarification.",
            "Give a short answer first.",
            "Add detail only if the interviewer invites it.",
        ],
        usage_guidance=[
            "A controlled pause is better than a rushed vague answer.",
            "Use structure markers such as 'first', 'then', and 'tradeoff'.",
            "If you do not know, say how you would investigate.",
        ],
        example_prompts=[
            "How would you debug a production issue you have never seen before?",
            "What would you do if your initial approach failed?",
        ],
        common_pitfalls=[
            "Filling silence with low-quality detail.",
            "Pretending certainty when the answer is unknown.",
            "Skipping the tradeoff or investigation path.",
        ],
    ),
    InterviewTechnique(
        id="trap_questions",
        title="Trap question reframing",
        category="risk",
        goal="Answer risky questions truthfully while reframing toward evidence and learning.",
        when_to_use=[
            "weakness questions",
            "failure questions",
            "salary or availability pressure",
        ],
        steps=[
            "Identify the risk behind the question.",
            "Answer directly without defensiveness.",
            "Add a concrete mitigation or learning.",
            "Bridge back to role-relevant evidence.",
        ],
        usage_guidance=[
            "Do not dodge the question.",
            "Use a real but bounded weakness or failure.",
            "Show changed behavior, not just good intention.",
        ],
        example_prompts=[
            "What is your biggest weakness?",
            "Tell me about a time you failed.",
        ],
        common_pitfalls=[
            "Using fake weaknesses.",
            "Blaming others.",
            "Over-sharing details that create new concerns.",
        ],
    ),
    InterviewTechnique(
        id="salary_negotiation",
        title="Salary negotiation framing",
        category="negotiation",
        goal="Discuss compensation without inventing benchmarks or weakening the application.",
        when_to_use=[
            "salary expectation questions",
            "offer-stage discussions",
            "scope and seniority alignment",
        ],
        steps=[
            "Anchor on role scope and seniority before numbers.",
            "State that expectations depend on full package and responsibilities.",
            "Use only verified personal constraints or stored offer evidence.",
            "Ask for the employer's range if it is not known.",
        ],
        usage_guidance=[
            "Do not present market claims without a verified source.",
            "Keep the tone collaborative and evidence-based.",
            "Separate minimum constraints from preferred target.",
        ],
        example_prompts=[
            "What are your salary expectations?",
            "Would you accept a lower base with stronger remote flexibility?",
        ],
        common_pitfalls=[
            "Inventing market benchmarks.",
            "Giving a single rigid number too early.",
            "Negotiating before role scope is clear.",
        ],
    ),
)


def list_techniques(*, category: str | None = None) -> list[dict[str, Any]]:
    """Return deterministic interview techniques, optionally filtered by category."""

    normalized_category = category.strip().lower() if category else None
    techniques = [
        technique
        for technique in _TECHNIQUES
        if normalized_category is None or technique.category == normalized_category
    ]
    return [asdict(technique) for technique in techniques]


def get_technique(technique_id: str) -> dict[str, Any]:
    """Return one technique by stable ID."""

    normalized_id = technique_id.strip().lower()
    for technique in _TECHNIQUES:
        if technique.id == normalized_id:
            return asdict(technique)
    raise InterviewTechniqueMissing(f"interview technique not found: {technique_id}")
