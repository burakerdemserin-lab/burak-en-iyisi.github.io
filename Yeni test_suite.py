import unittest
from unittest.mock import patch

import burak_ai


class BurakAITests(unittest.TestCase):

    def test_turkish(self):
        self.assertEqual(
            burak_ai.detect_language(
                "Bana güzel bir oyun yap"
            ),
            "tr"
        )

    def test_english(self):
        self.assertEqual(
            burak_ai.detect_language(
                "Please create a game"
            ),
            "en"
        )

    def test_spanish(self):
        self.assertEqual(
            burak_ai.detect_language(
                "Hola, quiero un juego"
            ),
            "es"
        )

    def test_japanese(self):
        self.assertEqual(
            burak_ai.detect_language("こんにちは"),
            "ja"
        )

    def test_korean(self):
        self.assertEqual(
            burak_ai.detect_language("안녕하세요"),
            "ko"
        )

    def test_arabic(self):
        self.assertEqual(
            burak_ai.detect_language("مرحبا"),
            "ar"
        )

    def test_browser_language(self):
        self.assertEqual(
            burak_ai.choose_language(
                "123",
                browser="de-DE"
            ),
            "de"
        )

    def test_manual_language(self):
        self.assertEqual(
            burak_ai.choose_language(
                "Hello",
                selected="tr"
            ),
            "tr"
        )

    def test_agent_count(self):
        self.assertEqual(
            len(burak_ai.select_agents(14)),
            14
        )

        self.assertEqual(
            len(burak_ai.select_agents(10)),
            10
        )

        self.assertEqual(
            len(burak_ai.select_agents(7)),
            7
        )

    def test_game_detection(self):
        self.assertEqual(
            burak_ai.detect_task(
                "Bana araba oyunu yap"
            ),
            "game"
        )

    def test_video_detection(self):
        self.assertEqual(
            burak_ai.detect_task(
                "Bana video yap"
            ),
            "video"
        )

    def test_incomplete_html(self):
        self.assertEqual(
            burak_ai.extract_html(
                "<html>Eksik"
            ),
            ""
        )

    def test_invalid_game(self):
        result = burak_ai.check_game(
            "<html></html>"
        )

        self.assertFalse(result["passed"])

    def test_mock_chat(self):
        with patch(
            "burak_ai.ask_qwen",
            return_value="Merhaba Burak!"
        ):
            result = burak_ai.run_company(
                "Merhaba",
                count=7
            )

        self.assertEqual(
            result["answer"],
            "Merhaba Burak!"
        )

    def test_empty_task(self):
        with self.assertRaises(ValueError):
            burak_ai.run_company("")


if __name__ == "__main__":
    unittest.main(verbosity=2)
