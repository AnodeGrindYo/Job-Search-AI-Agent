import unittest
from unittest.mock import patch
from urllib.error import URLError

from app.auth.session import AuthUser
from app.server.routes.admin_llm_models import (
    ModelDeletePayload,
    ModelTestPayload,
    admin_delete_llm_model,
    admin_llm_model_status,
    admin_test_llm_model,
)


def _admin_user() -> AuthUser:
    return AuthUser(
        id=1,
        email="admin@test.com",
        display_name="Admin",
        is_admin=True,
        is_local_dev=False,
    )


class AdminLlmModelsTests(unittest.TestCase):
    def test_status_degrades_when_ollama_is_unavailable(self) -> None:
        with patch(
            "app.server.routes.admin_llm_models._request_json",
            side_effect=URLError("offline"),
        ):
            result = admin_llm_model_status(admin=_admin_user())

        data = result["data"]
        self.assertFalse(data["reachable"])
        self.assertEqual(data["available_models"], [])
        self.assertIn("offline", data["error"])

    def test_status_serializes_available_models(self) -> None:
        def fake_request(path, **kwargs):
            if path == "/api/version":
                return {"version": "1.0"}
            if path == "/api/tags":
                return {
                    "models": [
                        {
                            "name": "qwen3:8b",
                            "size": 123,
                            "details": {"family": "qwen", "parameter_size": "8B"},
                        }
                    ]
                }
            if path == "/api/ps":
                return {"models": []}
            return {}

        with patch("app.server.routes.admin_llm_models._request_json", side_effect=fake_request):
            result = admin_llm_model_status(admin=_admin_user())

        data = result["data"]
        self.assertTrue(data["reachable"])
        self.assertEqual(data["available_models"][0]["name"], "qwen3:8b")
        self.assertEqual(data["available_models"][0]["details"]["family"], "qwen")

    def test_delete_requires_confirmation(self) -> None:
        from fastapi import HTTPException

        with self.assertRaises(HTTPException) as ctx:
            admin_delete_llm_model(
                ModelDeletePayload(name="qwen3:8b", confirm=False),
                admin=_admin_user(),
            )
        self.assertEqual(ctx.exception.status_code, 422)

    def test_model_test_does_not_return_prompt_or_response(self) -> None:
        with patch("app.server.routes.admin_llm_models.generate", return_value="OK"):
            result = admin_test_llm_model(
                ModelTestPayload(name="qwen3:8b", prompt="secret prompt"),
                admin=_admin_user(),
            )

        data = result["data"]
        self.assertTrue(data["ok"])
        self.assertNotIn("secret prompt", str(result))
        self.assertNotIn("OK", str(result))
        self.assertEqual(data["response_chars"], 2)


if __name__ == "__main__":
    unittest.main()
