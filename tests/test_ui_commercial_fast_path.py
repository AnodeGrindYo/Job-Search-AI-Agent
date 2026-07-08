from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class FrontendResetStateTests(unittest.TestCase):
    def test_legacy_frontend_source_tree_is_absent(self) -> None:
        self.assertFalse((ROOT / "ui" / "src").exists())
        self.assertFalse((ROOT / "ui" / "package.json").exists())

    def test_auth_me_still_returns_before_onboarding_resolution(self) -> None:
        source = (ROOT / "src/app/server/routes/auth.py").read_text(encoding="utf-8")
        get_me_start = source.index("def get_me(")
        onboarding_call = source.index("get_onboarding_state(connection, user.id)")
        cheap_context = source.index("_read_fast_onboarding_context(", get_me_start)
        cheap_return = source.index('"onboarding_complete": onboarding', get_me_start)

        self.assertLess(cheap_context, cheap_return)
        self.assertLess(cheap_return, onboarding_call)


if __name__ == "__main__":
    unittest.main()
