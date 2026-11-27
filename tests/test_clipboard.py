"""Unit & Integration Tests for SacredClipboardEngine

Verifies AC-03 (Clipboard Preservation):
- Non-destructive snapshot capture and atomic restoration.
- Unicode string read/write integrity with Arabic and UTF-8 characters.
- Sequence number progression on mutations.
"""

import unittest
import time
from src.core.clipboard import SacredClipboardEngine, SacredClipboardContext


class TestSacredClipboardEngine(unittest.TestCase):

    def setUp(self):
        self.engine = SacredClipboardEngine(lock_retries=10, retry_delay_ms=15)
        # Save pre-test clipboard state to restore after test completes
        self._initial_snapshot = self.engine.capture_snapshot()

    def tearDown(self):
        # Always restore user's original clipboard after each test
        self.engine.restore_snapshot(self._initial_snapshot)

    def test_unicode_text_read_and_write(self):
        test_arabic = "السلام عليكم ورحمة الله وبركاته - Aetheris InstantTrans 2026"
        success = self.engine.set_unicode_text(test_arabic)
        self.assertTrue(success, "Failed to set unicode text on clipboard.")

        read_back = self.engine.get_unicode_text()
        self.assertEqual(read_back, test_arabic, "Read text does not match written text.")

    def test_sacred_snapshot_and_restoration(self):
        # 1. Set baseline text
        baseline_text = "ORIGINAL_CRITICAL_USER_DATA_12345"
        self.engine.set_unicode_text(baseline_text)

        # 2. Capture snapshot
        snapshot = self.engine.capture_snapshot()
        self.assertTrue(len(snapshot) > 0, "Snapshot should contain formats.")

        # 3. Pollute clipboard with temporary translation text
        dirty_text = "TRANSLATED_INJECTED_ENGLISH_TEXT_TEMPORARY"
        self.engine.set_unicode_text(dirty_text)
        self.assertEqual(self.engine.get_unicode_text(), dirty_text)

        # 4. Sacred restore
        restore_success = self.engine.restore_snapshot(snapshot)
        self.assertTrue(restore_success, "Snapshot restoration returned false.")

        # 5. Verify original data is 100% intact
        restored_text = self.engine.get_unicode_text()
        self.assertEqual(
            restored_text, baseline_text,
            "Sacred restoration failed! Original clipboard data was corrupted or lost."
        )

    def test_sequence_number_progression(self):
        seq1 = self.engine.get_sequence_number()
        self.engine.set_unicode_text("Sequence test text")
        seq2 = self.engine.get_sequence_number()
        self.assertNotEqual(seq1, seq2, "Clipboard sequence number should increment on write.")

    def test_context_manager_preservation(self):
        original = "CONTEXT_MANAGER_PRESERVED_STRING"
        self.engine.set_unicode_text(original)

        with SacredClipboardContext(self.engine):
            self.engine.set_unicode_text("TEMPORARY_MODIFICATION")
            self.assertEqual(self.engine.get_unicode_text(), "TEMPORARY_MODIFICATION")

        # After exiting context, original text must be restored
        self.assertEqual(self.engine.get_unicode_text(), original)


if __name__ == "__main__":
    unittest.main()
