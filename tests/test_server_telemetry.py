from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.db import connect_database
from app.db.persistence.users import create_session, create_user
from app.server import create_app


def _create_user_token(app, *, consent_telemetry: bool) -> tuple[int, str]:
    connection = connect_database(app.state.sqlite_path)
    try:
        user = create_user(connection, "telemetry@example.com", "Telemetry User")
        token, _ = create_session(connection, user.id, label="telemetry-test")
        connection.execute(
            """
            INSERT INTO user_onboarding (
                user_id, step_consent_done, consent_json,
                wizard_started_at, created_at, updated_at
            )
            VALUES (?, 1, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);
            """,
            (user.id, json.dumps({"consent_telemetry": consent_telemetry})),
        )
        connection.commit()
        return user.id, token
    finally:
        connection.close()


class ServerTelemetryRoutesTests(unittest.TestCase):
    def test_frontend_telemetry_records_when_user_consented(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(root_dir=Path(tmp))
            user_id, token = _create_user_token(app, consent_telemetry=True)

            with TestClient(app) as client:
                response = client.post(
                    "/api/v1/telemetry/events",
                    headers={"Authorization": f"Bearer {token}"},
                    json={
                        "event": "ui.page_view",
                        "path": "/cv",
                        "target": "CvPage",
                        "properties": {"email": "must-not-persist@example.com"},
                    },
                )

            connection = connect_database(app.state.sqlite_path)
            try:
                row = connection.execute(
                    """
                    SELECT user_id, detail_json
                    FROM diagnostics_log
                    WHERE event_type = 'telemetry';
                    """
                ).fetchone()
            finally:
                connection.close()

        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.json(), {"recorded": True, "consented": True})
        self.assertEqual(row[0], user_id)
        detail = json.loads(row[1])
        self.assertEqual(detail["telemetry_event"], "ui.page_view")
        self.assertEqual(detail["properties"]["path"], "/cv")
        self.assertNotIn("email", detail["properties"])

    def test_frontend_telemetry_is_noop_without_user_consent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(root_dir=Path(tmp))
            _user_id, token = _create_user_token(app, consent_telemetry=False)

            with TestClient(app) as client:
                response = client.post(
                    "/api/v1/telemetry/events",
                    headers={"Authorization": f"Bearer {token}"},
                    json={"event": "ui.action", "path": "/", "target": "Assistant"},
                )

            connection = connect_database(app.state.sqlite_path)
            try:
                count = connection.execute(
                    "SELECT COUNT(*) FROM diagnostics_log WHERE event_type = 'telemetry';"
                ).fetchone()[0]
            finally:
                connection.close()

        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.json(), {"recorded": False, "consented": False})
        self.assertEqual(count, 0)

    def test_frontend_telemetry_noop_does_not_create_onboarding_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(root_dir=Path(tmp))
            connection = connect_database(app.state.sqlite_path)
            try:
                user = create_user(connection, "telemetry-no-onboarding@example.com", "")
                token, _ = create_session(connection, user.id, label="telemetry-test")
                connection.commit()
            finally:
                connection.close()

            with TestClient(app) as client:
                response = client.post(
                    "/api/v1/telemetry/events",
                    headers={"Authorization": f"Bearer {token}"},
                    json={"event": "ui.page_view", "path": "/"},
                )

            connection = connect_database(app.state.sqlite_path)
            try:
                onboarding_count = connection.execute(
                    "SELECT COUNT(*) FROM user_onboarding WHERE user_id = ?;",
                    (user.id,),
                ).fetchone()[0]
                telemetry_count = connection.execute(
                    "SELECT COUNT(*) FROM diagnostics_log WHERE event_type = 'telemetry';"
                ).fetchone()[0]
            finally:
                connection.close()

        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.json(), {"recorded": False, "consented": False})
        self.assertEqual(onboarding_count, 0)
        self.assertEqual(telemetry_count, 0)

    def test_frontend_telemetry_does_not_500_when_store_is_locked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(root_dir=Path(tmp))
            _user_id, token = _create_user_token(app, consent_telemetry=True)

            with TestClient(app) as client:
                with patch(
                    "app.server.routes.telemetry.emit",
                    side_effect=__import__("sqlite3").OperationalError("database is locked"),
                ):
                    response = client.post(
                        "/api/v1/telemetry/events",
                        headers={"Authorization": f"Bearer {token}"},
                        json={
                            "event": "ui.action",
                            "path": "/cv",
                            "target": "Importer",
                        },
                    )

        self.assertEqual(response.status_code, 202)
        self.assertEqual(
            response.json(),
            {
                "recorded": False,
                "consented": True,
                "degraded": "telemetry_store_busy",
            },
        )


if __name__ == "__main__":
    unittest.main()
