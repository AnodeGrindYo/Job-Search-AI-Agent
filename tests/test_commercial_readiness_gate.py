from __future__ import annotations

import unittest
from pathlib import Path


GATE_DOC = Path("docs/commercial_readiness_gate.md")


class CommercialReadinessGateDocumentTests(unittest.TestCase):
    def test_readiness_gate_document_exists_and_tracks_init_0160(self) -> None:
        content = GATE_DOC.read_text(encoding="utf-8")

        self.assertIn("INIT-0160", content)
        self.assertIn("LOCAL TECHNICAL P0 GATE PASS", content)

    def test_readiness_gate_lists_required_p0_boundaries(self) -> None:
        content = GATE_DOC.read_text(encoding="utf-8")

        required = [
            "Auth protection",
            "Tenant isolation",
            "Agent prompt-injection boundary",
            "Dry-run default",
            "Consent and quota gates",
            "Profile-required generic behavior",
            "Product CLI/API contract",
            "Persistent workflow reliability",
            "Secret hygiene",
            "Commercial regression matrix",
        ]
        for item in required:
            with self.subTest(item=item):
                self.assertIn(item, content)

    def test_readiness_gate_documents_llm_as_untrusted(self) -> None:
        content = " ".join(GATE_DOC.read_text(encoding="utf-8").split())

        for phrase in (
            "treats the LLM/tool caller as untrusted",
            "never chooses the effective account",
            "must not accept `user_id` as an input selector",
            "server-side consent, quota, ownership and idempotency checks",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, content)


if __name__ == "__main__":
    unittest.main()
