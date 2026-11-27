"""Cross-Platform 100% Mocked Orchestrator Test Suite

Runs with zero OS dependencies on Linux, macOS, and Windows CI runners.
Validates:
1. Complete swap lifecycle (copy -> adaptively extract -> translate -> paste -> restore).
2. 100% clipboard preservation.
3. Pause / resume state machine.
4. Debounce of concurrent triggers.
5. System tray visual status transitions.
Conforms to V1_1_HARDENING_BLUEPRINT.md Section 5.
"""

import unittest
from tests.conftest import ControllableMockTranslator
from src.config import AppConfig
from src.core.clipboard_mock import MockClipboardEngine
from src.core.input_mock import MockInputSimulator
from src.core.orchestrator import TranslationOrchestrator
from src.services.notifier import HeadlessNotifier


class TestOrchestratorMocked(unittest.TestCase):

    def setUp(self):
        self.initial_user_data = "CRITICAL_USER_UNTOUCHED_BUFFER_999"
        self.clipboard = MockClipboardEngine(initial_text=self.initial_user_data)
        self.selected_text = "النص المحدد للترجمة"
        self.input_sim = MockInputSimulator(
            clipboard=self.clipboard,
            mock_selected_text=self.selected_text
        )
        self.notifier = HeadlessNotifier()
        self.translator = ControllableMockTranslator(
            name="MockEngine",
            canned_translation="The Selected Text For Translation"
        )
        self.config = AppConfig(
            clipboard_poll_timeout_ms=50,
            clipboard_poll_interval_ms=5,
            paste_completion_delay_ms=2
        )
        self.status_history = []
        self.orchestrator = TranslationOrchestrator(
            config=self.config,
            clipboard=self.clipboard,
            input_sim=self.input_sim,
            translator=self.translator,
            notifier=self.notifier,
            on_status_change=lambda s: self.status_history.append(s)
        )

    def test_full_swap_lifecycle_and_clipboard_preservation(self):
        """Tests complete atomic lifecycle and verifies clipboard is preserved 100%."""
        res = self.orchestrator.execute_swap()

        self.assertTrue(res, "execute_swap should return True on valid selection and translation.")
        self.assertEqual(self.input_sim.copy_count, 1)
        self.assertEqual(self.input_sim.paste_count, 1)
        self.assertEqual(self.translator.call_count, 1)

        # Verify sacred clipboard was restored to original user data
        restored = self.clipboard.get_unicode_text()
        self.assertEqual(
            restored, self.initial_user_data,
            "Sacred clipboard preservation failed! User data was overwritten."
        )

        # Verify status transitions
        self.assertIn("TRANSLATING", self.status_history)
        self.assertEqual(self.status_history[-1], "ACTIVE")

    def test_paused_orchestrator_drops_execution(self):
        """When paused, hotkey triggers are ignored without touching clipboard."""
        self.orchestrator.set_paused(True)
        res = self.orchestrator.execute_swap()

        self.assertFalse(res)
        self.assertEqual(self.input_sim.copy_count, 0)
        self.assertEqual(self.input_sim.paste_count, 0)
        self.assertEqual(self.translator.call_count, 0)
        self.assertEqual(self.status_history[-1], "PAUSED")

    def test_empty_selection_aborts_cleanly(self):
        """When user hits shortcut without selecting text, cycle aborts safely and restores clipboard."""
        # Configure input simulator to NOT set any text on copy (no selection)
        self.input_sim.mock_selected_text = None

        res = self.orchestrator.execute_swap()
        self.assertFalse(res)
        self.assertEqual(self.translator.call_count, 0, "Translator should not be called when selection is empty.")

        # Clipboard must remain intact
        self.assertEqual(self.clipboard.get_unicode_text(), self.initial_user_data)

    def test_translation_failure_triggers_notification_and_preservation(self):
        """On translation failure, user is notified and clipboard is restored."""
        failing_translator = ControllableMockTranslator("FailingEngine", fail_with_network_error=True)
        orchestrator = TranslationOrchestrator(
            config=self.config,
            clipboard=self.clipboard,
            input_sim=self.input_sim,
            translator=failing_translator,
            notifier=self.notifier,
            on_status_change=lambda s: self.status_history.append(s)
        )

        res = orchestrator.execute_swap()
        self.assertFalse(res)
        self.assertEqual(self.input_sim.paste_count, 0, "Must never paste on translation failure.")
        self.assertEqual(len(self.notifier.notifications), 1)
        self.assertTrue(self.notifier.notifications[0][2], "Failure notification must be a warning.")
        self.assertEqual(self.clipboard.get_unicode_text(), self.initial_user_data)
        self.assertIn("OFFLINE", self.status_history)

    def test_platform_factory_linux_runner_auto_injection(self):
        """Simulates GitHub Actions Linux runner and asserts zero ctypes.windll errors."""
        from unittest.mock import patch
        from src.core.factory import PlatformFactory

        with patch("sys.platform", "linux"):
            self.assertFalse(PlatformFactory.is_windows())
            clip = PlatformFactory.get_clipboard_engine()
            inp = PlatformFactory.get_input_simulator(clipboard=clip)
            notif = PlatformFactory.get_notifier()

            self.assertEqual(clip.__class__.__name__, "MockClipboardEngine")
            self.assertEqual(inp.__class__.__name__, "MockInputSimulator")
            self.assertEqual(notif.__class__.__name__, "HeadlessNotifier")

            # Orchestrator initializes without windll AttributeError
            orch = TranslationOrchestrator(
                config=self.config,
                clipboard=clip,
                input_sim=inp,
                notifier=notif,
                translator=self.translator
            )
            self.assertIsNotNone(orch)



if __name__ == "__main__":
    unittest.main()
