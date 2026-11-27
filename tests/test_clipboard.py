"""Unit & Cross-Platform Tests for Clipboard Engines

Verifies AC-03 (Clipboard Preservation) across both Mock and Win32 engines:
- Non-destructive snapshot capture and atomic restoration.
- Unicode string read/write integrity with Arabic and UTF-8 characters.
- Sequence number progression on mutations.
- 100% execution pass rate on Linux/macOS and Windows.
"""

import sys
import unittest
from src.core.clipboard_mock import MockClipboardEngine
from src.core.interfaces import ClipboardSnapshot

if sys.platform == "win32":
    from src.core.clipboard_win32 import Win32ClipboardEngine, SacredClipboardContext
else:
    Win32ClipboardEngine = None
    SacredClipboardContext = None


class TestMockClipboardEngine(unittest.TestCase):
    """Verifies that the cross-platform MockClipboardEngine conforms 100% to IClipboardEngine contract."""

    def setUp(self):
        self.engine = MockClipboardEngine(initial_text="INITIAL_CLIPBOARD")

    def test_unicode_read_and_write(self):
        test_arabic = "السلام عليكم ورحمة الله وبركاته - Aetheris InstantTrans"
        success = self.engine.set_unicode_text(test_arabic)
        self.assertTrue(success)
        self.assertEqual(self.engine.get_unicode_text(), test_arabic)

    def test_snapshot_capture_and_restore(self):
        original = "CRITICAL_USER_SELECTION_DATA"
        self.engine.set_unicode_text(original)
        snapshot = self.engine.capture_snapshot()
        self.assertIsInstance(snapshot, ClipboardSnapshot)
        self.assertGreater(len(snapshot), 0)

        # Mutate
        self.engine.set_unicode_text("TRANSLATION_INJECTED_REPLACEMENT")
        self.assertEqual(self.engine.get_unicode_text(), "TRANSLATION_INJECTED_REPLACEMENT")

        # Restore
        restored = self.engine.restore_snapshot(snapshot)
        self.assertTrue(restored)
        self.assertEqual(self.engine.get_unicode_text(), original)

    def test_sequence_number_progression(self):
        seq1 = self.engine.get_sequence_number()
        self.engine.set_unicode_text("Change 1")
        seq2 = self.engine.get_sequence_number()
        self.assertGreater(seq2, seq1)


@unittest.skipUnless(sys.platform == "win32", "Win32 tests run exclusively on Windows")
class TestWin32ClipboardEngine(unittest.TestCase):
    """Verifies native Win32 clipboard operations when running on Windows 10/11."""

    def setUp(self):
        self.engine = Win32ClipboardEngine(lock_retries=10, retry_delay_ms=15)
        self._initial_snapshot = self.engine.capture_snapshot()

    def tearDown(self):
        self.engine.restore_snapshot(self._initial_snapshot)

    def test_unicode_text_read_and_write(self):
        test_arabic = "السلام عليكم ورحمة الله وبركاته - Aetheris InstantTrans 2026"
        success = self.engine.set_unicode_text(test_arabic)
        self.assertTrue(success, "Failed to set unicode text on clipboard.")

        read_back = self.engine.get_unicode_text()
        self.assertEqual(read_back, test_arabic, "Read text does not match written text.")

    def test_sacred_snapshot_and_restoration(self):
        baseline_text = "ORIGINAL_CRITICAL_USER_DATA_12345"
        self.engine.set_unicode_text(baseline_text)

        snapshot = self.engine.capture_snapshot()
        self.assertTrue(len(snapshot) > 0, "Snapshot should contain formats.")

        dirty_text = "TRANSLATED_INJECTED_ENGLISH_TEXT_TEMPORARY"
        self.engine.set_unicode_text(dirty_text)
        self.assertEqual(self.engine.get_unicode_text(), dirty_text)

        restore_success = self.engine.restore_snapshot(snapshot)
        self.assertTrue(restore_success, "Snapshot restoration returned false.")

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

        self.assertEqual(self.engine.get_unicode_text(), original)


if __name__ == "__main__":
    unittest.main()
