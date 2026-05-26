from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from app.applier.browser_model_agent import (
    MachineProfile,
    build_browser_agent_model_plan,
    build_model_prompt_for_result,
    extract_clarification_questions,
    recommend_browser_agent_models,
    validate_model_action_response,
)


class BrowserModelAgentTests(unittest.TestCase):
    def test_recommends_qwen36_for_detected_local_agentic_workflow(self) -> None:
        recommendations = recommend_browser_agent_models(
            MachineProfile(
                cpu_name="AMD Ryzen 5 5600X",
                system_ram_gb=31.9,
                gpu_name="NVIDIA GeForce RTX 3070",
                gpu_vram_gb=8.0,
            ),
            (
                "qwen3.6:35b-a3b",
                "qwen3-coder:30b",
                "nemotron-cascade-2:latest",
                "qwen3:8b",
            ),
        )

        self.assertEqual(recommendations[0].role, "frontier_cloud_candidate")
        self.assertEqual(recommendations[0].model, "qwen3.7-max")
        self.assertEqual(recommendations[1].role, "primary_local_browser_agent_planner")
        self.assertEqual(recommendations[1].model, "qwen3.6:35b-a3b")
        self.assertEqual(recommendations[2].role, "local_coder_comparison_candidate")
        self.assertEqual(recommendations[3].role, "comparison_reasoning_candidate")
        self.assertEqual(recommendations[4].role, "fast_fallback")

    def test_extracts_reusable_profile_questions_from_batch_blockers(self) -> None:
        batch = {
            "result": {
                "results": [
                    {
                        "application_id": 29,
                        "status": "blocked",
                        "blockers": [
                            "[id='linkedin']:missing_linkedin",
                            "[id='portfolio']:missing_portfolio",
                        ],
                        "actions": [
                            {
                                "action": "fill",
                                "selector": "[id='custom']",
                                "status": "skipped",
                                "detail": "manual_required",
                            }
                        ],
                    },
                    {
                        "application_id": 38,
                        "status": "blocked",
                        "blockers": ["[name='github']:missing_github"],
                        "actions": [],
                    },
                ]
            }
        }

        questions = extract_clarification_questions(batch)
        keys = {question.key for question in questions}

        self.assertIn("missing_linkedin", keys)
        self.assertIn("missing_github", keys)
        self.assertIn("missing_portfolio", keys)
        self.assertIn("manual_required:[id='custom']", keys)
        linkedin = next(question for question in questions if question.key == "missing_linkedin")
        self.assertEqual(linkedin.application_ids, (29,))
        self.assertTrue(linkedin.reusable)
        manual = next(question for question in questions if question.key.startswith("manual_required:"))
        self.assertFalse(manual.reusable)

    def test_model_plan_builds_prompts_without_llm_by_default(self) -> None:
        batch = {
            "status": "browser_application_proof_batch",
            "result": {
                "results": [
                    {
                        "application_id": 29,
                        "apply_url": "https://example.test/apply",
                        "final_url": "https://example.test/apply",
                        "status": "blocked",
                        "blockers": ["[id='linkedin']:missing_linkedin"],
                        "actions": [{"action": "open", "detail": "https://example.test/apply"}],
                    },
                    {
                        "application_id": 55,
                        "status": "blocked",
                        "blockers": ["#password:account_password_required"],
                        "actions": [],
                    },
                ]
            },
        }
        with tempfile.TemporaryDirectory(prefix="fjc_model_agent_") as tmp:
            path = Path(tmp) / "batch.json"
            path.write_text(json.dumps(batch), encoding="utf-8")

            plan = build_browser_agent_model_plan(
                path,
                machine=MachineProfile(system_ram_gb=32, gpu_vram_gb=8),
                installed_models=("qwen3.6:35b-a3b", "qwen3-coder:30b", "qwen3:8b"),
                prompt_limit=5,
            )

        self.assertEqual(plan.recommendations[1].model, "qwen3.6:35b-a3b")
        self.assertEqual(len(plan.prompts), 1)
        self.assertEqual(plan.prompts[0].application_id, 29)
        self.assertEqual(plan.prompts[0].model, "qwen3.6:35b-a3b")
        self.assertEqual(plan.model_outputs, ())

    def test_model_prompt_includes_visual_context_artifacts_and_candidates(self) -> None:
        result = {
            "application_id": 8,
            "apply_url": "https://example.test/careers",
            "final_url": "https://example.test/careers",
            "status": "blocked",
            "blockers": ["no_visible_fields"],
            "artifacts": {
                "screenshot_before": "C:\\proof\\8\\screenshot_before.png",
                "dom_before": "C:\\proof\\8\\dom_before.html",
            },
            "actions": [
                {
                    "action": "navigation_reject",
                    "selector": "[data-fjc-browser-nav='fjc-nav-1']",
                    "status": "skipped",
                    "detail": "navigation_rejected_no_apply_intent",
                },
                {
                    "action": "navigate",
                    "selector": "[data-fjc-browser-nav='fjc-nav-2']",
                    "status": "ok",
                    "detail": "https://example.test/jobs/backend-engineer",
                },
            ],
        }

        prompt = build_model_prompt_for_result(result)

        self.assertIn("visual_browser_context", prompt)
        self.assertIn("screenshot_before", prompt)
        self.assertIn("visible_action_candidates", prompt)
        self.assertIn("[data-fjc-browser-nav='fjc-nav-2']", prompt)
        self.assertIn("human could perform", prompt)

    def test_model_prompt_compacts_visible_candidates_and_recent_events(self) -> None:
        result = {
            "application_id": 206,
            "status": "blocked",
            "blockers": ["no_visible_fields"],
            "actions": [
                {
                    "action": "navigation_reject",
                    "selector": f"[data-fjc-browser-nav='fjc-nav-{index}']",
                    "status": "skipped",
                    "detail": f"navigation_rejected_no_apply_intent_{index}",
                }
                for index in range(30)
            ],
        }

        prompt = build_model_prompt_for_result(result)

        self.assertIn("[data-fjc-browser-nav='fjc-nav-0']", prompt)
        self.assertIn("[data-fjc-browser-nav='fjc-nav-11']", prompt)
        self.assertNotIn("[data-fjc-browser-nav='fjc-nav-12']", prompt)
        self.assertIn("recent_browser_events", prompt)
        self.assertIn("navigation_rejected_no_apply_intent_29", prompt)
        self.assertNotIn("navigation_rejected_no_apply_intent_20", prompt)

    def test_model_plan_can_execute_injected_generate_function(self) -> None:
        batch = {
            "result": {
                "results": [
                    {
                        "application_id": 29,
                        "status": "blocked",
                        "blockers": ["[id='linkedin']:missing_linkedin"],
                        "actions": [
                            {
                                "action": "navigation_reject",
                                "selector": "[data-fjc-browser-nav='fjc-nav-1']",
                                "status": "skipped",
                                "detail": "navigation_rejected_no_apply_intent",
                            }
                        ],
                    }
                ]
            }
        }
        with tempfile.TemporaryDirectory(prefix="fjc_model_agent_") as tmp:
            path = Path(tmp) / "batch.json"
            path.write_text(json.dumps(batch), encoding="utf-8")
            plan = build_browser_agent_model_plan(
                path,
                machine=MachineProfile(system_ram_gb=32, gpu_vram_gb=8),
                installed_models=("qwen3-coder:30b",),
                generate_fn=lambda prompt: json.dumps(
                    {
                        "next_action": {
                            "type": "click",
                            "selector": "[data-fjc-browser-nav='fjc-nav-1']",
                        }
                    }
                ),
            )

        self.assertEqual(len(plan.model_outputs), 1)
        self.assertEqual(plan.model_outputs[0]["application_id"], 29)
        self.assertIsNone(plan.model_outputs[0]["response_error"])
        self.assertEqual(
            plan.model_outputs[0]["policy_decision"]["reason"],
            "safe_public_action",
        )

    def test_model_plan_records_llm_errors_as_policy_rejections(self) -> None:
        batch = {
            "result": {
                "results": [
                    {
                        "application_id": 29,
                        "status": "blocked",
                        "blockers": ["no_visible_fields"],
                        "actions": [],
                    }
                ]
            }
        }
        with tempfile.TemporaryDirectory(prefix="fjc_model_agent_") as tmp:
            path = Path(tmp) / "batch.json"
            path.write_text(json.dumps(batch), encoding="utf-8")

            def failing_generate(_prompt: str) -> str:
                raise TimeoutError("model timeout")

            plan = build_browser_agent_model_plan(
                path,
                machine=MachineProfile(system_ram_gb=32, gpu_vram_gb=8),
                installed_models=("qwen3:8b",),
                generate_fn=failing_generate,
            )

        self.assertEqual(len(plan.model_outputs), 1)
        self.assertEqual(plan.model_outputs[0]["response"], "")
        self.assertEqual(plan.model_outputs[0]["response_error"]["type"], "TimeoutError")
        self.assertEqual(
            plan.model_outputs[0]["policy_decision"]["reason"],
            "llm_error:TimeoutError",
        )

    def test_model_action_validation_accepts_safe_visible_click(self) -> None:
        result = {
            "actions": [
                {
                    "action": "navigation_reject",
                    "selector": "[data-fjc-browser-nav='fjc-nav-7']",
                    "status": "skipped",
                    "detail": "navigation_rejected_no_apply_intent",
                }
            ]
        }

        decision = validate_model_action_response(
            result,
            json.dumps(
                {
                    "next_action": {
                        "type": "click",
                        "selector": "[data-fjc-browser-nav='fjc-nav-7']",
                    }
                }
            ),
        )

        self.assertTrue(decision.accepted)
        self.assertEqual(decision.reason, "safe_public_action")
        self.assertEqual(decision.action_type, "click")

    def test_model_action_validation_rejects_submit_and_unknown_selector(self) -> None:
        result = {
            "actions": [
                {
                    "action": "navigate",
                    "selector": "[data-fjc-browser-nav='fjc-nav-2']",
                    "status": "ok",
                    "detail": "https://example.test/jobs/backend-engineer",
                }
            ]
        }

        submit = validate_model_action_response(
            result,
            json.dumps(
                {
                    "next_action": {
                        "type": "submit",
                        "selector": "[data-fjc-browser-nav='fjc-nav-2']",
                    }
                }
            ),
        )
        unknown = validate_model_action_response(
            result,
            json.dumps(
                {
                    "next_action": {
                        "type": "click",
                        "selector": "[data-fjc-browser-nav='missing']",
                    }
                }
            ),
        )

        self.assertFalse(submit.accepted)
        self.assertEqual(submit.reason, "forbidden_submit_action")
        self.assertFalse(unknown.accepted)
        self.assertEqual(unknown.reason, "selector_not_in_visible_candidates")

    def test_model_action_validation_rejects_account_policy_candidate(self) -> None:
        result = {
            "actions": [
                {
                    "action": "navigation_reject",
                    "selector": "button:nth-of-type(2)",
                    "status": "skipped",
                    "detail": "navigation_rejected_account_or_policy",
                }
            ]
        }

        decision = validate_model_action_response(
            result,
            json.dumps(
                {
                    "next_action": {
                        "type": "click",
                        "selector": "button:nth-of-type(2)",
                    }
                }
            ),
        )

        self.assertFalse(decision.accepted)
        self.assertEqual(decision.reason, "candidate_rejected_account_policy_or_challenge")

    def test_model_action_validation_accepts_user_question(self) -> None:
        decision = validate_model_action_response(
            {},
            """```json
            {"user_question": "What notice period should I use?"}
            ```""",
        )

        self.assertTrue(decision.accepted)
        self.assertEqual(decision.reason, "user_question")
        self.assertEqual(decision.user_question, "What notice period should I use?")


if __name__ == "__main__":
    unittest.main()
