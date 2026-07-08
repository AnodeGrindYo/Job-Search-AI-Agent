from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.cv_profile import upsert_cv_profile
from app.db import connect_database
from app.db.persistence.users import create_session, create_user
from app.server import create_app


class ServerAuthRoutesTests(unittest.TestCase):
    def _create_token(
        self,
        app,
        *,
        email: str,
        display_name: str,
        is_admin: bool = False,
    ) -> str:
        connection = connect_database(app.state.sqlite_path)
        try:
            user = create_user(
                connection,
                email,
                display_name,
                is_admin=is_admin,
            )
            token, _session = create_session(connection, user.id, label="test")
            connection.commit()
            return token
        finally:
            connection.close()

    def _create_local_admin_token(self, app) -> str:
        connection = connect_database(app.state.sqlite_path)
        try:
            token, _session = create_session(connection, 1, label="admin-test")
            connection.commit()
            return token
        finally:
            connection.close()

    def test_auth_me_route_is_mounted_by_create_app(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(root_dir=Path(tmp))

            with TestClient(app) as client:
                response = client.get("/api/v1/auth/me")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.json(),
            {"detail": "Authentication required. Provide a Bearer token."},
        )

    def test_auth_users_requires_authentication_without_crashing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(root_dir=Path(tmp))

            with TestClient(app) as client:
                response = client.get("/api/v1/auth/users")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.json(),
            {"detail": "Authentication required. Provide a Bearer token."},
        )

    def test_auth_users_rejects_non_admin_user_without_crashing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(root_dir=Path(tmp))
            token = self._create_token(
                app,
                email="member@example.com",
                display_name="Member",
                is_admin=False,
            )

            with TestClient(app) as client:
                response = client.get(
                    "/api/v1/auth/users",
                    headers={"Authorization": f"Bearer {token}"},
                )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json(), {"detail": "Admin access required."})

    def test_auth_me_does_not_create_onboarding_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(root_dir=Path(tmp))
            token = self._create_token(
                app,
                email="fresh@example.com",
                display_name="",
                is_admin=False,
            )

            with TestClient(app) as client:
                response = client.get(
                    "/api/v1/auth/me",
                    headers={"Authorization": f"Bearer {token}"},
                )

            connection = connect_database(app.state.sqlite_path)
            try:
                onboarding_rows = connection.execute(
                    "SELECT COUNT(*) FROM user_onboarding WHERE user_id = ?;",
                    (response.json()["user_id"],),
                ).fetchone()[0]
            finally:
                connection.close()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["onboarding_complete"], False)
        self.assertEqual(response.json()["next_wizard_step"], "profile")
        self.assertEqual(onboarding_rows, 0)

    def test_auth_users_admin_receives_real_db_connection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(root_dir=Path(tmp))
            token = self._create_local_admin_token(app)

            with TestClient(app) as client:
                response = client.get(
                    "/api/v1/auth/users",
                    headers={"Authorization": f"Bearer {token}"},
                )

        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(response.json(), list)
        self.assertTrue(
            any(user["email"] == "local@dev" for user in response.json())
        )

    def test_auth_sessions_admin_route_receives_real_db_connection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(root_dir=Path(tmp))
            admin_token = self._create_local_admin_token(app)
            self._create_token(
                app,
                email="target@example.com",
                display_name="Target User",
                is_admin=False,
            )

            with TestClient(app) as client:
                response = client.post(
                    "/api/v1/auth/sessions",
                    headers={"Authorization": f"Bearer {admin_token}"},
                    json={"email": "target@example.com", "label": "cli"},
                )

        self.assertEqual(response.status_code, 201)
        payload = response.json()
        self.assertEqual(payload["email"], "target@example.com")
        self.assertEqual(payload["label"], "cli")
        self.assertIn("token", payload)

    def test_created_beta_user_can_receive_persisted_session_token(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(root_dir=Path(tmp))
            admin_token = self._create_local_admin_token(app)

            with TestClient(app) as client:
                create_response = client.post(
                    "/api/v1/auth/users",
                    headers={"Authorization": f"Bearer {admin_token}"},
                    json={
                        "email": "created-user@example.com",
                        "display_name": "Created User",
                    },
                )
                session_response = client.post(
                    "/api/v1/auth/sessions",
                    headers={"Authorization": f"Bearer {admin_token}"},
                    json={
                        "email": "created-user@example.com",
                        "label": "created-user-token",
                    },
                )

                self.assertEqual(create_response.status_code, 201)
                self.assertEqual(session_response.status_code, 201)
                token = session_response.json()["token"]
                me_response = client.get(
                    "/api/v1/auth/me",
                    headers={"Authorization": f"Bearer {token}"},
                )

        self.assertEqual(me_response.status_code, 200)
        self.assertEqual(me_response.json()["email"], "created-user@example.com")

    def test_auth_me_does_not_invent_display_name_from_cv_or_long_answer(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(root_dir=Path(tmp))
            token = self._create_token(
                app,
                email="guided@example.com",
                display_name="Je suis fiable avec les clients",
                is_admin=False,
            )
            connection = connect_database(app.state.sqlite_path)
            try:
                user_id = connection.execute(
                    "SELECT id FROM users WHERE email = ?;",
                    ("guided@example.com",),
                ).fetchone()[0]
                upsert_cv_profile(
                    connection,
                    user_id=user_id,
                    headline="Assistante administrative junior",
                    target_roles=["Assistante administrative"],
                )
                connection.commit()
            finally:
                connection.close()

            with TestClient(app) as client:
                response = client.get(
                    "/api/v1/auth/me",
                    headers={"Authorization": f"Bearer {token}"},
                )

        payload = response.json()
        self.assertEqual(response.status_code, 200)
        self.assertTrue(payload["onboarding_complete"])
        self.assertIsNone(payload["display_name"])
        self.assertIsNone(payload["profile_display_name"])

    def test_admin_password_login_returns_admin_token(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(root_dir=Path(tmp))

            with TestClient(app) as client:
                login_response = client.post(
                    "/api/v1/admin/auth/password-login",
                    json={"password": "JSUISPASLADMIN!"},
                )
                self.assertEqual(login_response.status_code, 201)
                self.assertEqual(login_response.json()["user_id"], -1)
                token = login_response.json()["token"]
                me_response = client.get(
                    "/api/v1/auth/me",
                    headers={"Authorization": f"Bearer {token}"},
                )

        self.assertEqual(me_response.status_code, 200)
        self.assertTrue(me_response.json()["is_admin"])
        self.assertEqual(me_response.json()["email"], "admin@fastjob.local")

    def test_user_auth_namespace_does_not_expose_admin_password_login(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(root_dir=Path(tmp))

            with TestClient(app) as client:
                response = client.post(
                    "/api/v1/auth/admin-password-login",
                    json={"password": "JSUISPASLADMIN!"},
                )

        self.assertEqual(response.status_code, 404)

    def test_admin_password_login_bootstraps_admin_in_existing_user_database(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root_dir = Path(tmp)
            app = create_app(root_dir=root_dir)
            connection = connect_database(app.state.sqlite_path)
            try:
                connection.execute(
                    "DELETE FROM users WHERE email IN ('admin@fastjob.local', 'local@dev');"
                )
                connection.execute(
                    """
                    INSERT INTO users (
                        email, display_name, status, is_admin, account_kind,
                        created_at, updated_at
                    )
                    VALUES (
                        'existing@example.com', 'Existing User', 'active', 0,
                        'beta_user', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
                    );
                    """
                )
                connection.commit()
            finally:
                connection.close()

            app = create_app(root_dir=root_dir)
            with TestClient(app) as client:
                response = client.post(
                    "/api/v1/admin/auth/password-login",
                    json={"password": "JSUISPASLADMIN!"},
                )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["email"], "admin@fastjob.local")

    def test_admin_password_login_rejects_wrong_password(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(root_dir=Path(tmp))

            with TestClient(app) as client:
                response = client.post(
                    "/api/v1/admin/auth/password-login",
                    json={"password": "wrong"},
                )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json(), {"detail": "Invalid admin password."})


if __name__ == "__main__":
    unittest.main()
