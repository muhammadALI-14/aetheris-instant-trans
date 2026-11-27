"""Unit Tests for Multi-Tier Adaptive Latency & Clipboard Sensing

Verifies:
1. Tier 1 sensing (0-30ms, 5ms interval) for rapid GUI applications.
2. Tier 2 sensing (30-100ms, 10ms interval) for Electron apps (Slack, Teams).
3. Tier 3 sensing (100-250ms, 25ms interval) for heavy legacy apps (Excel).
4. Timeout recovery when no text is selected.
Conforms to V1_1_HARDENING_BLUEPRINT.md Section 3.4.
"""

import threading
import time
import unittest
from src.core.clipboard_mock import MockClipboardEngine
from src.core.orchestrator import TranslationOrchestrator
from src.config import AppConfig


class TestAdaptiveSensing(unittest.TestCase):

    def setUp(self):
        self.clipboard = MockClipboardEngine(initial_text="BASELINE_TEXT")
        self.config = AppConfig(
            adaptive_tier1_max_ms=30,
            adaptive_tier1_interval_ms=5,
            adaptive_tier2_max_ms=100,
            adaptive_tier2_interval_ms=10,
            adaptive_tier3_max_ms=250,
            adaptive_tier3_interval_ms=25,
            clipboard_poll_timeout_ms=250
        )
        self.orchestrator = TranslationOrchestrator(
            config=self.config,
            clipboard=self.clipboard
        )

    def test_tier1_rapid_sensing(self):
        """Simulates rapid application responding in 10ms (Tier 1)."""
        baseline_seq = self.clipboard.get_sequence_number()
        baseline_text = self.clipboard.get_unicode_text()

        def _delayed_write():
            time.sleep(0.010)  # 10ms delay
            self.clipboard.set_unicode_text("RAPID_TIER1_TEXT")

        threading.Thread(target=_delayed_write, daemon=True).start()

        start = time.perf_counter()
        updated, text = self.orchestrator.wait_for_clipboard_update(
            baseline_seq=baseline_seq,
            baseline_text=baseline_text,
            max_timeout_ms=250
        )
        elapsed_ms = (time.perf_counter() - start) * 1000.0

        self.assertTrue(updated)
        self.assertEqual(text, "RAPID_TIER1_TEXT")
        self.assertLess(elapsed_ms, 35.0, "Tier 1 should capture within ~30ms.")

    def test_tier2_electron_sensing(self):
        """Simulates heavy Electron app responding in 60ms (Tier 2)."""
        baseline_seq = self.clipboard.get_sequence_number()
        baseline_text = self.clipboard.get_unicode_text()

        def _delayed_write():
            time.sleep(0.060)  # 60ms delay
            self.clipboard.set_unicode_text("ELECTRON_TIER2_TEXT")

        threading.Thread(target=_delayed_write, daemon=True).start()

        start = time.perf_counter()
        updated, text = self.orchestrator.wait_for_clipboard_update(
            baseline_seq=baseline_seq,
            baseline_text=baseline_text,
            max_timeout_ms=250
        )
        elapsed_ms = (time.perf_counter() - start) * 1000.0

        self.assertTrue(updated)
        self.assertEqual(text, "ELECTRON_TIER2_TEXT")
        self.assertGreater(elapsed_ms, 55.0)
        self.assertLess(elapsed_ms, 110.0)

    def test_tier3_heavy_app_sensing(self):
        """Simulates heavy legacy app / Excel responding in 160ms (Tier 3)."""
        baseline_seq = self.clipboard.get_sequence_number()
        baseline_text = self.clipboard.get_unicode_text()

        def _delayed_write():
            time.sleep(0.160)  # 160ms delay
            self.clipboard.set_unicode_text("EXCEL_TIER3_TEXT")

        threading.Thread(target=_delayed_write, daemon=True).start()

        start = time.perf_counter()
        updated, text = self.orchestrator.wait_for_clipboard_update(
            baseline_seq=baseline_seq,
            baseline_text=baseline_text,
            max_timeout_ms=250
        )
        elapsed_ms = (time.perf_counter() - start) * 1000.0

        self.assertTrue(updated)
        self.assertEqual(text, "EXCEL_TIER3_TEXT")
        self.assertGreater(elapsed_ms, 150.0)
        self.assertLess(elapsed_ms, 240.0)

    def test_timeout_when_no_text_selected(self):
        """When target application does not update clipboard, timeout safely triggers without hangs."""
        baseline_seq = self.clipboard.get_sequence_number()
        baseline_text = self.clipboard.get_unicode_text()

        start = time.perf_counter()
        updated, text = self.orchestrator.wait_for_clipboard_update(
            baseline_seq=baseline_seq,
            baseline_text=baseline_text,
            max_timeout_ms=80  # Short timeout for test speed
        )
        elapsed_ms = (time.perf_counter() - start) * 1000.0

        self.assertFalse(updated)
        self.assertIsNone(text)
        self.assertGreaterEqual(elapsed_ms, 75.0)


if __name__ == "__main__":
    unittest.main()
