from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence.users import create_user
from app.security.secrets import (
    decrypt_secret,
    encrypt_secret,
    get_user_secret,
    get_user_secret_metadata,
    load_or_create_local_secret_key,
    store_user_secret,
)


class LocalSecretStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_secrets_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = bootstrap_from_config(config)
        self.connection = connect_database(self.sqlite_path)
        create_user(self.connection, "secrets-b@example.test", "Secrets B")
        self.connection.commit()
        self.key = load_or_create_local_secret_key(self.root_dir)

    def tearDown(self) -> None:
        self.connection.close()

    def test_encrypt_round_trip(self) -> None:
        encrypted = encrypt_secret("ghp_example_secret_123456789", self.key)
        self.assertNotIn("ghp_example_secret_123456789", encrypted)
        self.assertEqual(
            decrypt_secret(encrypted, self.key),
            "ghp_example_secret_123456789",
        )

    def test_store_and_load_secret_per_user(self) -> None:
        store_user_secret(
            self.connection,
            user_id=1,
            secret_name="github_token",
            secret_value="ghp_alice_secret_value",
            key=self.key,
        )
        store_user_secret(
            self.connection,
            user_id=2,
            secret_name="github_token",
            secret_value="ghp_bob_secret_value",
            key=self.key,
        )

        self.assertEqual(
            get_user_secret(
                self.connection,
                user_id=1,
                secret_name="github_token",
                key=self.key,
            ),
            "ghp_alice_secret_value",
        )
        self.assertEqual(
            get_user_secret(
                self.connection,
                user_id=2,
                secret_name="github_token",
                key=self.key,
            ),
            "ghp_bob_secret_value",
        )
        metadata = get_user_secret_metadata(
            self.connection,
            user_id=1,
            secret_name="github_token",
        )
        self.assertTrue(metadata.configured)
        self.assertEqual(metadata.masked_value, "ghp_...alue")

