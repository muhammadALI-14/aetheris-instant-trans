"""Clipboard module entrypoint and backward-compatibility router.

Imports platform-specific clipboard engines cleanly without breaking legacy imports.
"""

import sys
from src.core.interfaces import IClipboardEngine, ClipboardSnapshot

CF_TEXT = 1
CF_BITMAP = 2
CF_OEMTEXT = 7
CF_DIB = 8
CF_UNICODETEXT = 13
CF_HDROP = 15
CF_LOCALE = 16
CF_DIBV5 = 17

if sys.platform == "win32":
    from src.core.clipboard_win32 import (
        Win32ClipboardEngine,
        SacredClipboardEngine,
        SacredClipboardContext,
        user32,
        kernel32,
    )
else:
    from src.core.clipboard_mock import MockClipboardEngine as SacredClipboardEngine
    from src.core.clipboard_win32 import SacredClipboardContext
    Win32ClipboardEngine = SacredClipboardEngine
    user32 = None
    kernel32 = None

__all__ = [
    "IClipboardEngine",
    "ClipboardSnapshot",
    "Win32ClipboardEngine",
    "SacredClipboardEngine",
    "SacredClipboardContext",
    "user32",
    "kernel32",
    "CF_TEXT",
    "CF_BITMAP",
    "CF_OEMTEXT",
    "CF_DIB",
    "CF_UNICODETEXT",
    "CF_HDROP",
    "CF_LOCALE",
    "CF_DIBV5",
]
