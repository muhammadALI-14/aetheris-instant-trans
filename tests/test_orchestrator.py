"""Unit & Integration Tests for TranslationOrchestrator

Verifies atomic lifecycle, state machine pause/resume,
no-selection detection, and offline fallback recovery.
"""

import unittest
from src.config import AppConfig
from src.core.orchestrator import TranslationOrchestrator
from src.core.clipboard import SacredClipboardEngine
from src.services.translator import ITranslationClient, TranslationRequest, TranslationResponse
from src.services.notifier import NativeNotifier


class MockInputSimulator:
    def __init__(self, clipboard: SacredClipboardEngine):
        self.clipboard = clipboard
        self.copy_count = 0
        self.paste_count = 0
        self.mock_selected_text = "نص عربي محدد للاختبار"

    def simulate_copy(self):
        self.copy_count += 1
        # Simulate copying mock selected text to clipboard
        if self.mock_selected_text is not None:
            self.clipboard.set_unicode_text(self.mock_selected_text)

    def simulate_paste(self):
        self.paste_count += 1


class MockNotifier(NativeNotifier):
    def __init__(self):
        self.notified_titles = []
        self.notified_messages = []

    def notify(self, title: str, message: str, is_warning: bool = True):
        self.notified_titles.append(title)
        self.notified_messages.append(message)


class TestTranslationOrchestrator(unittest.TestCase):

    def setUp(self):
        self.clipboard = SacredClipboardEngine()
        self._initial_snapshot = self.clipboard.capture_snapshot()
        self.input_sim = MockInputSimulator(self.clipboard)
        self.notifier = MockNotifier()
        self.config = AppConfig(
            clipboard_poll_timeout_ms=50,
            clipboard_poll_interval_ms=5,
            paste_completion_delay_ms=5
        )

    def tearDown(self):
        self.clipboard.restore_snapshot(self._initial_snapshot)

    def test_paused_state_ignores_trigger(self):
        orchestrator = TranslationOrchestrator(
            config=self.config,
            clipboard=self.clipboard,
            input_sim=self.input_sim,
            notifier=self.notifier
        )
        orchestrator.set_paused(True)

        res = orchestrator.execute_swap()
        self.assertFalse(res, "Orchestrator should return False when paused.")
        self.assertEqual(self.input_sim.copy_count, 0)
        self.assertEqual(self.input_sim.paste_count, 0)

    def test_successful_swap_and_preservation(self):
        # Set original user clipboard
        original_user_data = "MY_ORIGINAL_URL_OR_TEXT_HTTP"
        self.clipboard.set_unicode_text(original_user_data)

        class FastTranslator(ITranslationClient):
            def translate(self, req: TranslationRequest) -> TranslationResponse:
                return TranslationResponse(
                    success=True,
                    translated_text="Selected Arabic text for testing (English)",
                    latency_ms=25.0
                )

        orchestrator = TranslationOrchestrator(
            config=self.config,
            clipboard=self.clipboard,
            input_sim=self.input_sim,
            translator=FastTranslator(),
            notifier=self.notifier
        )

        res = orchestrator.execute_swap()
        self.assertTrue(res, "execute_swap should return True on success.")
        self.assertEqual(self.input_sim.copy_count, 1)
        self.assertEqual(self.input_sim.paste_count, 1)

        # Verify that original user clipboard was preserved
        restored = self.clipboard.get_unicode_text()
        self.assertEqual(restored, original_user_data, "Clipboard was not restored after successful swap!")

    def test_failure_fallback_and_notification(self):
        original_user_data = "SECURE_CLIPBOARD_DATA_999"
        self.clipboard.set_unicode_text(original_user_data)

        class FailingTranslator(ITranslationClient):
            def translate(self, req: TranslationRequest) -> TranslationResponse:
                return TranslationResponse(
                    success=False,
                    error_message="Network offline timeout"
                )

        orchestrator = TranslationOrchestrator(
            config=self.config,
            clipboard=self.clipboard,
            input_sim=self.input_sim,
            translator=FailingTranslator(),
            notifier=self.notifier
        )

        res = orchestrator.execute_swap()
        self.assertFalse(res, "execute_swap should return False when translation fails.")
        self.assertEqual(self.input_sim.paste_count, 0, "Should not paste on translation failure.")
        self.assertEqual(len(self.notifier.notified_titles), 1, "Should notify user on failure.")
        self.assertIn("Translation unavailable", self.notifier.notified_messages[0])

        # Verify clipboard remains preserved
        restored = self.clipboard.get_unicode_text()
        self.assertEqual(restored, original_user_data, "Clipboard was not preserved on failure!")


if __name__ == "__main__":
    unittest.main()
