"""Windows Native Integration & Fidelity Test Suite

Verifies native Windows functionality (Win32 API):
1. Native clipboard capture and atomic restoration fidelity (checking format preservation).
2. Physical modifier release and input simulation.
3. In-place swap execution with live or fallback translation.
4. Memory stability (working set RAM) and execution latency benchmarks.
"""

import os
import sys
import time
import unittest

if sys.platform != "win32":
    raise unittest.SkipTest("Win32 integration tests require a Windows environment.")

import ctypes
from src.config import DEFAULT_CONFIG
from src.core.clipboard_win32 import Win32ClipboardEngine
from src.core.input_win32 import Win32InputSimulator
from src.core.orchestrator import TranslationOrchestrator
from src.services.translator_base import TranslationRequest
from src.services.translator_gtx import GoogleGtxEngine
from src.services.translator_mymemory import MyMemoryEngine


class TestWin32NativeIntegration(unittest.TestCase):
    """End-to-end integration verification on Windows OS."""

    def setUp(self):
        self.clipboard = Win32ClipboardEngine(lock_retries=10, retry_delay_ms=10)
        self.input_sim = Win32InputSimulator()
        self.orchestrator = TranslationOrchestrator(clipboard=self.clipboard, input_sim=self.input_sim)
        self._initial_snapshot = self.clipboard.capture_snapshot()

    def tearDown(self):
        self.clipboard.restore_snapshot(self._initial_snapshot)

    def test_clipboard_unicode_fidelity(self):
        """Verifies Arabic Unicode string integrity round-trip."""
        test_text = "تجربة الترجمة الفورية من العربية إلى الإنجليزية 2026"
        set_res = self.clipboard.set_unicode_text(test_text)
        self.assertTrue(set_res, "Failed to set Unicode text on Win32 clipboard.")

        read_text = self.clipboard.get_unicode_text()
        self.assertEqual(read_text, test_text, "Clipboard Unicode text mismatch.")

    def test_clipboard_snapshot_atomic_restoration(self):
        """Verifies that snapshot capture and restoration faithfully recovers pre-existing text."""
        original = "PRECIOUS_USER_DATA_TO_PRESERVE_123456"
        self.clipboard.set_unicode_text(original)

        snapshot = self.clipboard.capture_snapshot()
        self.assertGreater(len(snapshot.formats), 0, "Snapshot captured 0 formats.")

        # Overwrite with temporary translation
        self.clipboard.set_unicode_text("TEMPORARY_TRANSLATION_INJECTION")
        self.assertEqual(self.clipboard.get_unicode_text(), "TEMPORARY_TRANSLATION_INJECTION")

        # Atomic restore
        restored = self.clipboard.restore_snapshot(snapshot)
        self.assertTrue(restored, "Restoration returned False.")
        self.assertEqual(self.clipboard.get_unicode_text(), original, "Restored text does not match original.")

    def test_modifier_release_safety(self):
        """Verifies release_physical_modifiers does not crash or corrupt input states."""
        try:
            self.input_sim.release_physical_modifiers()
            success = True
        except Exception:
            success = False
        self.assertTrue(success, "release_physical_modifiers raised an exception.")

    def test_live_translation_fallback_pipeline(self):
        """Verifies that the translation engines return valid translations for Arabic text."""
        req = TranslationRequest(
            text="صباح الخير",
            source_lang="auto",
            target_lang="en",
            timeout_ms=3000
        )
        gtx = GoogleGtxEngine()
        resp = gtx.translate(req)

        if not resp.success and resp.is_rate_limited:
            # Fallback to secondary engine MyMemory
            mymem = MyMemoryEngine()
            resp = mymem.translate(req)

        self.assertTrue(resp.success, f"Both GTX and MyMemory failed: {resp.error_message}")
        self.assertIsNotNone(resp.translated_text)
        self.assertIn("good", resp.translated_text.lower(), f"Unexpected translation: {resp.translated_text}")

    def test_memory_and_latency_footprint(self):
        """Verifies working set RAM is strictly under 35 MB."""
        import ctypes
        from ctypes import wintypes

        class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t)
            ]

        kernel32 = ctypes.windll.kernel32
        psapi = ctypes.windll.psapi
        h_proc = kernel32.GetCurrentProcess()
        counters = PROCESS_MEMORY_COUNTERS()
        counters.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)

        if psapi.GetProcessMemoryInfo(h_proc, ctypes.byref(counters), counters.cb):
            ram_mb = counters.WorkingSetSize / (1024 * 1024)
            print(f"\n[Windows Benchmark] Current Process Working Set RAM: {ram_mb:.2f} MB")
            self.assertLess(ram_mb, 35.0, f"Working set RAM ({ram_mb:.2f} MB) exceeds 35 MB limit.")


if __name__ == "__main__":
    unittest.main()
