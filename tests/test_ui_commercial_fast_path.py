from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class CommercialChatFastPathTests(unittest.TestCase):
    def test_chat_uses_local_intents_before_backend_streaming(self) -> None:
        source = (ROOT / "ui/src/features/assistant/ChatHomePage.tsx").read_text(
            encoding="utf-8"
        )

        local_route = source.index("const localReply = routeIntent(text);")
        stream_route = source.index("assistantApi\n      .respondStream")

        self.assertLess(local_route, stream_route)
        self.assertIn("if (localReply.matched)", source)

    def test_profile_intent_does_not_surface_github_by_default(self) -> None:
        source = (ROOT / "ui/src/features/assistant/intents.tsx").read_text(
            encoding="utf-8"
        )
        profile_block_start = source.index('id: "profile"')
        profile_block_end = source.index('id: "sources"')
        profile_block = source[profile_block_start:profile_block_end]

        self.assertNotIn("GitHub", profile_block)
        self.assertNotIn("github", profile_block.lower())

    def test_link_widget_tiles_are_real_navigation_links(self) -> None:
        source = (
            ROOT / "ui/src/features/assistant/widgets/LinkWidget.tsx"
        ).read_text(encoding="utf-8")

        self.assertIn('import { Link } from "react-router-dom";', source)
        self.assertIn("<Link", source)
        self.assertIn("to={action.to}", source)
        self.assertNotIn("<article", source)

    def test_empty_openings_guard_ignores_default_any_remote_level(self) -> None:
        source = (ROOT / "ui/src/features/openings/OpeningsPage.tsx").read_text(
            encoding="utf-8"
        )

        self.assertIn('["any", "indifferent", "none"].includes(remoteLevel)', source)
        self.assertIn("meaningfulRemoteLevel ? remoteLevel : \"\"", source)


if __name__ == "__main__":
    unittest.main()
