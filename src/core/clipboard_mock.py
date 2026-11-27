"""Mock In-Memory Clipboard Engine for Cross-Platform CI (Linux/macOS)

Pure Python implementation of IClipboardEngine with zero OS dependencies.
Guarantees 100% test compatibility across Ubuntu, macOS, and headless environments.
Conforms to V1_1_HARDENING_BLUEPRINT.md Section 3.3.
"""

from typing import Dict, List, Optional, Tuple, Union
import threading

from src.core.interfaces import IClipboardEngine, ClipboardSnapshot

CF_TEXT = 1
CF_BITMAP = 2
CF_UNICODETEXT = 13


class MockClipboardEngine(IClipboardEngine):
    """In-memory thread-safe mock clipboard for cross-platform test suites."""

    def __init__(self, initial_text: Optional[str] = None):
        self._lock = threading.Lock()
        self._seq: int = 1
        self._text: Optional[str] = initial_text
        self._formats: Dict[int, bytes] = {}
        if initial_text is not None:
            self._formats[CF_UNICODETEXT] = (initial_text + "\x00").encode("utf-16-le")

    def capture_snapshot(self) -> ClipboardSnapshot:
        with self._lock:
            formats_tuple = tuple((fmt, data) for fmt, data in self._formats.items())
            return ClipboardSnapshot(formats=formats_tuple, sequence_number=self._seq)

    def restore_snapshot(self, snapshot: Union[ClipboardSnapshot, List[Tuple[int, bytes]], Tuple[Tuple[int, bytes], ...]]) -> bool:
        with self._lock:
            self._formats.clear()
            formats_to_restore = snapshot.formats if isinstance(snapshot, ClipboardSnapshot) else snapshot
            self._text = None
            for fmt, data in formats_to_restore:
                self._formats[fmt] = data
                if fmt == CF_UNICODETEXT:
                    try:
                        self._text = data.decode("utf-16-le").rstrip("\x00")
                    except Exception:
                        self._text = None
            self._seq += 1
            return True

    def get_unicode_text(self) -> Optional[str]:
        with self._lock:
            return self._text

    def set_unicode_text(self, text: str) -> bool:
        with self._lock:
            self._text = text
            self._formats[CF_UNICODETEXT] = (text + "\x00").encode("utf-16-le")
            self._seq += 1
            return True

    def get_sequence_number(self) -> int:
        with self._lock:
            return self._seq
