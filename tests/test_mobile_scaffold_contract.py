from __future__ import annotations

import json
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
MOBILE_DIR = REPO_ROOT / "mobile"
CONTRACT_PATH = MOBILE_DIR / "android-scaffold-contract.json"


class MobileScaffoldContractTests(unittest.TestCase):
    def _load_contract(self) -> dict:
        with CONTRACT_PATH.open("r", encoding="utf-8") as file:
            return json.load(file)

    def test_contract_file_exists_and_targets_evo_0040_b(self) -> None:
        self.assertTrue(CONTRACT_PATH.exists())
        contract = self._load_contract()

        self.assertEqual(contract["tracking_item"], "EVO-0040")
        self.assertEqual(contract["slice"], "EVO-0040-B")
        self.assertEqual(contract["status"], "contract_only")

    def test_contract_declares_android_native_direction_without_pwa_or_ios_scope(self) -> None:
        contract = self._load_contract()

        self.assertEqual(contract["platform"]["primary"], "android")
        self.assertIn("ios", contract["platform"]["excluded_for_this_slice"])
        self.assertIn("web_pwa", contract["platform"]["excluded_for_this_slice"])
        self.assertEqual(contract["runtime_direction"]["framework"], "react_native")

    def test_contract_keeps_mobile_as_api_client_not_source_of_truth(self) -> None:
        contract = self._load_contract()
        backend_contract = contract["backend_contract"]

        self.assertEqual(backend_contract["source_of_truth"], "fastapi_backend_local_sqlite")
        self.assertFalse(backend_contract["mobile_source_of_truth"])
        self.assertEqual(backend_contract["rest_base_path"], "/api/v1")
        self.assertEqual(backend_contract["websocket_path"], "/ws")
        self.assertEqual(sorted(backend_contract["transport"]), ["rest", "websocket"])

    def test_initial_screens_are_bounded_to_existing_backend_paths(self) -> None:
        contract = self._load_contract()
        screens = contract["initial_screens"]
        screen_ids = {screen["id"] for screen in screens}

        self.assertEqual(
            screen_ids,
            {
                "dashboard",
                "applications",
                "cv_documents",
                "interview_prep",
                "profile",
            },
        )
        for screen in screens:
            self.assertTrue(screen["api_paths"])
            for api_path in screen["api_paths"]:
                method, path = api_path.split(" ", 1)
                self.assertIn(method, {"GET", "PATCH", "PUT"})
                self.assertTrue(path.startswith("/api/v1/"))

    def test_live_updates_use_existing_websocket_without_claiming_android_push(self) -> None:
        contract = self._load_contract()
        live_updates = contract["live_updates"]

        self.assertEqual(live_updates["path"], "/ws")
        self.assertEqual(live_updates["event_source"], "fastapi_event_bus")
        self.assertEqual(live_updates["mobile_push_status"], "planned_not_implemented")

    def test_slice_b_has_no_generated_native_or_node_toolchain_artifacts(self) -> None:
        forbidden_paths = [
            MOBILE_DIR / "package.json",
            MOBILE_DIR / "package-lock.json",
            MOBILE_DIR / "yarn.lock",
            MOBILE_DIR / "pnpm-lock.yaml",
            MOBILE_DIR / "app.json",
            MOBILE_DIR / "android",
            MOBILE_DIR / "ios",
            MOBILE_DIR / "babel.config.js",
            MOBILE_DIR / "metro.config.js",
        ]

        for forbidden_path in forbidden_paths:
            self.assertFalse(forbidden_path.exists(), str(forbidden_path))

        contract = self._load_contract()
        self.assertEqual(contract["runtime_direction"]["toolchain_status"], "not_installed")
        self.assertEqual(contract["validation"]["node_requirement"], "none_for_slice_b")


if __name__ == "__main__":
    unittest.main()
