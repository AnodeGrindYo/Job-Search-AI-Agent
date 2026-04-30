from __future__ import annotations

import json
import unittest
from pathlib import Path

from app.server.websocket.events import EventType


REPO_ROOT = Path(__file__).resolve().parents[1]
MOBILE_DIR = REPO_ROOT / "mobile"
CONTRACT_PATH = MOBILE_DIR / "android-scaffold-contract.json"
SHELL_PATH = MOBILE_DIR / "android-shell.json"
NOTIFICATIONS_PATH = MOBILE_DIR / "android-notifications-contract.json"
IPHONE_CONTRACT_PATH = MOBILE_DIR / "iphone-scaffold-contract.json"
IPHONE_SHELL_PATH = MOBILE_DIR / "iphone-shell.json"
IPHONE_NOTIFICATIONS_PATH = MOBILE_DIR / "iphone-notifications-contract.json"


class MobileScaffoldContractTests(unittest.TestCase):
    def _load_contract(self) -> dict:
        with CONTRACT_PATH.open("r", encoding="utf-8") as file:
            return json.load(file)

    def _load_shell(self) -> dict:
        with SHELL_PATH.open("r", encoding="utf-8") as file:
            return json.load(file)

    def _load_notifications(self) -> dict:
        with NOTIFICATIONS_PATH.open("r", encoding="utf-8") as file:
            return json.load(file)

    def _load_iphone_contract(self) -> dict:
        with IPHONE_CONTRACT_PATH.open("r", encoding="utf-8") as file:
            return json.load(file)

    def _load_iphone_shell(self) -> dict:
        with IPHONE_SHELL_PATH.open("r", encoding="utf-8") as file:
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

    def test_android_shell_file_declares_evo_0040_c_without_runtime_claims(self) -> None:
        self.assertTrue(SHELL_PATH.exists())
        shell = self._load_shell()

        self.assertEqual(shell["tracking_item"], "EVO-0040")
        self.assertEqual(shell["slice"], "EVO-0040-C")
        self.assertEqual(shell["status"], "declarative_shell_only")
        self.assertFalse(shell["runtime_claims"]["runnable_app"])
        self.assertFalse(shell["runtime_claims"]["react_native_dependencies_installed"])
        self.assertFalse(shell["runtime_claims"]["native_project_generated"])
        self.assertFalse(shell["runtime_claims"]["android_push_enabled"])

    def test_android_shell_navigation_matches_scaffold_screen_scope(self) -> None:
        contract = self._load_contract()
        shell = self._load_shell()

        contract_screen_ids = [screen["id"] for screen in contract["initial_screens"]]
        shell_screen_ids = [screen["id"] for screen in shell["screens"]]

        self.assertEqual(shell["navigation"]["platform"], "android")
        self.assertEqual(shell["navigation"]["mode"], "bottom_tabs")
        self.assertEqual(shell["navigation"]["primary_routes"], contract_screen_ids)
        self.assertEqual(shell_screen_ids, contract_screen_ids)

    def test_android_shell_reuses_existing_backend_paths_only(self) -> None:
        contract = self._load_contract()
        shell = self._load_shell()
        contract_paths_by_screen = {
            screen["id"]: screen["api_paths"] for screen in contract["initial_screens"]
        }

        self.assertEqual(
            shell["api_client"]["source_of_truth"],
            contract["backend_contract"]["source_of_truth"],
        )
        self.assertFalse(shell["api_client"]["mobile_source_of_truth"])
        self.assertEqual(
            shell["api_client"]["rest_base_path"],
            contract["backend_contract"]["rest_base_path"],
        )
        self.assertEqual(
            shell["api_client"]["websocket_path"],
            contract["backend_contract"]["websocket_path"],
        )
        self.assertEqual(
            sorted(shell["api_client"]["transport"]),
            sorted(contract["backend_contract"]["transport"]),
        )

        for screen in shell["screens"]:
            self.assertEqual(screen["api_paths"], contract_paths_by_screen[screen["id"]])

    def test_android_shell_forbids_source_of_truth_scoring_sync_and_push_claims(self) -> None:
        shell = self._load_shell()
        forbidden_capabilities = set(shell["forbidden_capabilities"])

        self.assertIn("mobile_persistence_source_of_truth", forbidden_capabilities)
        self.assertIn("mobile_business_scoring", forbidden_capabilities)
        self.assertIn("direct_google_sheets_sync", forbidden_capabilities)
        self.assertIn("android_push_notifications", forbidden_capabilities)
        self.assertIn("unvalidated_background_worker_control", forbidden_capabilities)
        self.assertEqual(shell["validation"]["node_requirement"], "none_for_slice_c")

    def test_android_notifications_contract_declares_evo_0040_d_without_push_claims(self) -> None:
        self.assertTrue(NOTIFICATIONS_PATH.exists())
        notifications = self._load_notifications()
        runtime_claims = notifications["runtime_claims"]

        self.assertEqual(notifications["tracking_item"], "EVO-0040")
        self.assertEqual(notifications["slice"], "EVO-0040-D")
        self.assertEqual(notifications["status"], "planning_stub_only")
        self.assertFalse(runtime_claims["android_push_enabled"])
        self.assertFalse(runtime_claims["fcm_configured"])
        self.assertFalse(runtime_claims["backend_push_gateway"])
        self.assertFalse(runtime_claims["device_token_registration"])
        self.assertFalse(runtime_claims["background_handler"])
        self.assertFalse(runtime_claims["notification_permission_flow"])
        self.assertFalse(runtime_claims["production_ready"])

    def test_android_notifications_reuse_existing_websocket_event_source(self) -> None:
        shell = self._load_shell()
        notifications = self._load_notifications()
        event_source = notifications["event_source"]

        self.assertEqual(event_source["transport"], "websocket")
        self.assertEqual(event_source["path"], shell["api_client"]["websocket_path"])
        self.assertEqual(event_source["source"], "fastapi_event_bus")
        self.assertEqual(event_source["fallback_polling"], "not_implemented")

    def test_android_notifications_event_candidates_are_bounded_to_known_events(self) -> None:
        notifications = self._load_notifications()
        known_event_types = {event_type.value for event_type in EventType}
        channel_ids = {
            channel["id"] for channel in notifications["planned_android_surface"]["channels"]
        }

        self.assertTrue(notifications["event_candidates"])
        for event_candidate in notifications["event_candidates"]:
            self.assertIn(event_candidate["event_type"], known_event_types)
            self.assertIn(event_candidate["channel"], channel_ids)
            self.assertIn(event_candidate["priority"], {"default", "high"})
            self.assertTrue(event_candidate["template_key"])
            self.assertTrue(event_candidate["entity_ref"].endswith("_id"))

    def test_android_notifications_payload_policy_avoids_sensitive_data(self) -> None:
        notifications = self._load_notifications()
        payload_policy = notifications["payload_policy"]

        self.assertEqual(payload_policy["strategy"], "opaque_reference_only")
        self.assertTrue(payload_policy["requires_backend_resolution"])
        self.assertIn("entity_id", payload_policy["allowed_fields"])
        self.assertIn("template_key", payload_policy["allowed_fields"])
        self.assertIn("candidate_email", payload_policy["forbidden_fields"])
        self.assertIn("candidate_phone", payload_policy["forbidden_fields"])
        self.assertIn("cv_content", payload_policy["forbidden_fields"])
        self.assertIn("letter_body", payload_policy["forbidden_fields"])
        self.assertIn("raw_llm_output", payload_policy["forbidden_fields"])

    def test_android_notifications_forbid_production_push_dependencies_and_token_storage(self) -> None:
        notifications = self._load_notifications()
        forbidden_capabilities = set(notifications["forbidden_capabilities"])
        prerequisites = set(notifications["implementation_prerequisites"])

        self.assertIn("production_android_push", forbidden_capabilities)
        self.assertIn("firebase_dependency", forbidden_capabilities)
        self.assertIn("device_token_persistence", forbidden_capabilities)
        self.assertIn("background_execution", forbidden_capabilities)
        self.assertIn("pii_in_notification_payloads", forbidden_capabilities)
        self.assertIn("validated_mobile_toolchain", prerequisites)
        self.assertIn("backend_push_contract", prerequisites)
        self.assertIn("device_token_storage_policy", prerequisites)
        self.assertEqual(notifications["validation"]["node_requirement"], "none_for_slice_d")

    def test_iphone_contract_file_exists_and_targets_evo_0041_b(self) -> None:
        self.assertTrue(IPHONE_CONTRACT_PATH.exists())
        contract = self._load_iphone_contract()

        self.assertEqual(contract["tracking_item"], "EVO-0041")
        self.assertEqual(contract["slice"], "EVO-0041-B")
        self.assertEqual(contract["status"], "contract_only")

    def test_iphone_contract_declares_native_direction_without_android_or_pwa_scope(self) -> None:
        contract = self._load_iphone_contract()

        self.assertEqual(contract["platform"]["primary"], "iphone")
        self.assertIn("android", contract["platform"]["excluded_for_this_slice"])
        self.assertIn("web_pwa", contract["platform"]["excluded_for_this_slice"])
        self.assertEqual(contract["runtime_direction"]["framework"], "react_native")

    def test_iphone_contract_keeps_mobile_as_api_client_not_source_of_truth(self) -> None:
        contract = self._load_iphone_contract()
        backend_contract = contract["backend_contract"]

        self.assertEqual(backend_contract["source_of_truth"], "fastapi_backend_local_sqlite")
        self.assertFalse(backend_contract["mobile_source_of_truth"])
        self.assertEqual(backend_contract["rest_base_path"], "/api/v1")
        self.assertEqual(backend_contract["websocket_path"], "/ws")
        self.assertEqual(sorted(backend_contract["transport"]), ["rest", "websocket"])

    def test_iphone_initial_screens_are_bounded_to_existing_backend_paths(self) -> None:
        contract = self._load_iphone_contract()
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

    def test_iphone_live_updates_reuse_existing_websocket_without_claiming_apns(self) -> None:
        contract = self._load_iphone_contract()
        live_updates = contract["live_updates"]

        self.assertEqual(live_updates["path"], "/ws")
        self.assertEqual(live_updates["event_source"], "fastapi_event_bus")
        self.assertEqual(live_updates["mobile_push_status"], "planned_not_implemented")
        self.assertEqual(live_updates["apns_status"], "not_implemented")

    def test_iphone_slice_b_has_no_generated_native_node_or_cocoapods_artifacts(self) -> None:
        forbidden_paths = [
            MOBILE_DIR / "package.json",
            MOBILE_DIR / "package-lock.json",
            MOBILE_DIR / "yarn.lock",
            MOBILE_DIR / "pnpm-lock.yaml",
            MOBILE_DIR / "app.json",
            MOBILE_DIR / "android",
            MOBILE_DIR / "ios",
            MOBILE_DIR / "Podfile",
            MOBILE_DIR / "Podfile.lock",
            MOBILE_DIR / "babel.config.js",
            MOBILE_DIR / "metro.config.js",
        ]

        for forbidden_path in forbidden_paths:
            self.assertFalse(forbidden_path.exists(), str(forbidden_path))

        contract = self._load_iphone_contract()
        self.assertEqual(contract["runtime_direction"]["toolchain_status"], "not_installed")
        self.assertEqual(contract["runtime_direction"]["cocoapods"], "not_present_in_slice_b")
        self.assertEqual(
            contract["runtime_direction"]["xcode_project"],
            "not_present_in_slice_b",
        )
        self.assertEqual(contract["validation"]["node_requirement"], "none_for_slice_b")

    def test_iphone_shell_file_declares_evo_0041_c_without_runtime_claims(self) -> None:
        self.assertTrue(IPHONE_SHELL_PATH.exists())
        shell = self._load_iphone_shell()

        self.assertEqual(shell["tracking_item"], "EVO-0041")
        self.assertEqual(shell["slice"], "EVO-0041-C")
        self.assertEqual(shell["status"], "declarative_shell_only")
        self.assertFalse(shell["runtime_claims"]["runnable_app"])
        self.assertFalse(shell["runtime_claims"]["react_native_dependencies_installed"])
        self.assertFalse(shell["runtime_claims"]["native_project_generated"])
        self.assertFalse(shell["runtime_claims"]["apns_enabled"])

    def test_iphone_shell_navigation_matches_scaffold_screen_scope(self) -> None:
        contract = self._load_iphone_contract()
        shell = self._load_iphone_shell()

        contract_screen_ids = [screen["id"] for screen in contract["initial_screens"]]
        shell_screen_ids = [screen["id"] for screen in shell["screens"]]

        self.assertEqual(shell["navigation"]["platform"], "iphone")
        self.assertEqual(shell["navigation"]["mode"], "tab_bar")
        self.assertEqual(shell["navigation"]["primary_routes"], contract_screen_ids)
        self.assertEqual(shell_screen_ids, contract_screen_ids)

    def test_iphone_shell_reuses_existing_backend_paths_only(self) -> None:
        contract = self._load_iphone_contract()
        shell = self._load_iphone_shell()
        contract_paths_by_screen = {
            screen["id"]: screen["api_paths"] for screen in contract["initial_screens"]
        }

        self.assertEqual(
            shell["api_client"]["source_of_truth"],
            contract["backend_contract"]["source_of_truth"],
        )
        self.assertFalse(shell["api_client"]["mobile_source_of_truth"])
        self.assertEqual(
            shell["api_client"]["rest_base_path"],
            contract["backend_contract"]["rest_base_path"],
        )
        self.assertEqual(
            shell["api_client"]["websocket_path"],
            contract["backend_contract"]["websocket_path"],
        )
        self.assertEqual(
            sorted(shell["api_client"]["transport"]),
            sorted(contract["backend_contract"]["transport"]),
        )

        for screen in shell["screens"]:
            self.assertEqual(screen["api_paths"], contract_paths_by_screen[screen["id"]])

    def test_iphone_shell_forbids_source_of_truth_scoring_sync_and_apns_claims(self) -> None:
        shell = self._load_iphone_shell()
        forbidden_capabilities = set(shell["forbidden_capabilities"])

        self.assertIn("mobile_persistence_source_of_truth", forbidden_capabilities)
        self.assertIn("mobile_business_scoring", forbidden_capabilities)
        self.assertIn("direct_google_sheets_sync", forbidden_capabilities)
        self.assertIn("apns_push_notifications", forbidden_capabilities)
        self.assertIn("unvalidated_background_worker_control", forbidden_capabilities)
        self.assertEqual(shell["validation"]["node_requirement"], "none_for_slice_c")


    def test_iphone_notifications_contract_declares_evo_0041_d_without_push_claims(self) -> None:
        self.assertTrue(IPHONE_NOTIFICATIONS_PATH.exists())
        notifications = self._load_iphone_notifications()
        runtime_claims = notifications["runtime_claims"]

        self.assertEqual(notifications["tracking_item"], "EVO-0041")
        self.assertEqual(notifications["slice"], "EVO-0041-D")
        self.assertEqual(notifications["status"], "planning_stub_only")
        self.assertFalse(runtime_claims["apns_enabled"])
        self.assertFalse(runtime_claims["apple_push_configured"])
        self.assertFalse(runtime_claims["backend_push_gateway"])
        self.assertFalse(runtime_claims["device_token_registration"])
        self.assertFalse(runtime_claims["background_handler"])
        self.assertFalse(runtime_claims["notification_permission_flow"])
        self.assertFalse(runtime_claims["production_ready"])

    def test_iphone_notifications_reuse_existing_websocket_event_source(self) -> None:
        shell = self._load_iphone_shell()
        notifications = self._load_iphone_notifications()
        event_source = notifications["event_source"]

        self.assertEqual(event_source["transport"], "websocket")
        self.assertEqual(event_source["path"], shell["api_client"]["websocket_path"])
        self.assertEqual(event_source["source"], "fastapi_event_bus")
        self.assertEqual(event_source["fallback_polling"], "not_implemented")

    def test_iphone_notifications_event_candidates_are_bounded_to_known_events(self) -> None:
        notifications = self._load_iphone_notifications()
        known_event_types = {event_type.value for event_type in EventType}
        category_identifiers = {
            category["identifier"] for category in notifications["planned_iphone_surface"]["categories"]
        }

        self.assertTrue(notifications["event_candidates"])
        for event_candidate in notifications["event_candidates"]:
            self.assertIn(event_candidate["event_type"], known_event_types)
            self.assertIn(event_candidate["category"], category_identifiers)
            self.assertIn(event_candidate["priority"], {"default", "high"})
            self.assertTrue(event_candidate["template_key"])
            self.assertTrue(event_candidate["entity_ref"].endswith("_id"))

    def test_iphone_notifications_payload_policy_avoids_sensitive_data(self) -> None:
        notifications = self._load_iphone_notifications()
        payload_policy = notifications["payload_policy"]

        self.assertEqual(payload_policy["strategy"], "opaque_reference_only")
        self.assertTrue(payload_policy["requires_backend_resolution"])
        self.assertIn("event_type", payload_policy["allowed_fields"])
        self.assertIn("timestamp", payload_policy["allowed_fields"])
        self.assertIn("entity_type", payload_policy["allowed_fields"])
        self.assertIn("entity_id", payload_policy["allowed_fields"])
        self.assertIn("template_key", payload_policy["allowed_fields"])
        self.assertIn("candidate_email", payload_policy["forbidden_fields"])
        self.assertIn("candidate_phone", payload_policy["forbidden_fields"])
        self.assertIn("cv_content", payload_policy["forbidden_fields"])
        self.assertIn("letter_body", payload_policy["forbidden_fields"])
        self.assertIn("profile_notes", payload_policy["forbidden_fields"])
        self.assertIn("raw_llm_output", payload_policy["forbidden_fields"])
        self.assertIn("google_sheets_row", payload_policy["forbidden_fields"])

    def test_iphone_notifications_forbid_production_push_dependencies_and_token_storage(self) -> None:
        notifications = self._load_iphone_notifications()
        forbidden_capabilities = set(notifications["forbidden_capabilities"])
        prerequisites = set(notifications["implementation_prerequisites"])

        self.assertIn("production_iphone_push", forbidden_capabilities)
        self.assertIn("apns_dependency", forbidden_capabilities)
        self.assertIn("device_token_persistence", forbidden_capabilities)
        self.assertIn("background_execution", forbidden_capabilities)
        self.assertIn("direct_google_sheets_sync", forbidden_capabilities)
        self.assertIn("mobile_source_of_truth", forbidden_capabilities)
        self.assertIn("pii_in_notification_payloads", forbidden_capabilities)
        self.assertIn("validated_mobile_toolchain", prerequisites)
        self.assertIn("generated_iphone_project", prerequisites)
        self.assertIn("backend_push_contract", prerequisites)
        self.assertIn("secret_management_for_apns", prerequisites)
        self.assertIn("device_token_storage_policy", prerequisites)
        self.assertIn("user_permission_flow", prerequisites)
        self.assertIn("notification_opt_out_policy", prerequisites)
        self.assertEqual(notifications["validation"]["node_requirement"], "none_for_slice_d")

    def _load_iphone_notifications(self) -> dict:
        with IPHONE_NOTIFICATIONS_PATH.open("r", encoding="utf-8") as file:
            return json.load(file)


if __name__ == "__main__":
    unittest.main()
