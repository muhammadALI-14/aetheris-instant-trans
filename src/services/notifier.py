"""Desktop Notification Services (Native Win32 & Headless Notifier)

Delivers non-intrusive feedback when translation fails, network drops, or engine fails over.
Conforms to V1_1_HARDENING_BLUEPRINT.md Section 3.3.
"""

import logging
import sys
import threading
from typing import List, Optional, Tuple

from src.core.interfaces import INotifier

logger = logging.getLogger("InstantTrans.Notifier")

if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    shell32 = ctypes.windll.shell32

    NIM_ADD = 0x00000000
    NIM_MODIFY = 0x00000001
    NIM_DELETE = 0x00000002

    NIF_MESSAGE = 0x00000001
    NIF_ICON = 0x00000002
    NIF_TIP = 0x00000004
    NIF_INFO = 0x00000010

    NIIF_NONE = 0x00000000
    NIIF_INFO = 0x00000001
    NIIF_WARNING = 0x00000002
    NIIF_ERROR = 0x00000003

    class GUID(ctypes.Structure):
        _fields_ = [
            ("Data1", wintypes.DWORD),
            ("Data2", wintypes.WORD),
            ("Data3", wintypes.WORD),
            ("Data4", ctypes.c_byte * 8)
        ]

    class NOTIFYICONDATAW(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.DWORD),
            ("hWnd", wintypes.HWND),
            ("uID", wintypes.UINT),
            ("uFlags", wintypes.UINT),
            ("uCallbackMessage", wintypes.UINT),
            ("hIcon", wintypes.HICON),
            ("szTip", wintypes.WCHAR * 128),
            ("dwState", wintypes.DWORD),
            ("dwStateMask", wintypes.DWORD),
            ("szInfo", wintypes.WCHAR * 256),
            ("uTimeoutOrVersion", wintypes.UINT),
            ("szInfoTitle", wintypes.WCHAR * 64),
            ("dwInfoFlags", wintypes.DWORD),
            ("guidItem", GUID),
            ("hBalloonIcon", wintypes.HICON)
        ]

    shell32.Shell_NotifyIconW.argtypes = [wintypes.DWORD, ctypes.POINTER(NOTIFYICONDATAW)]
    shell32.Shell_NotifyIconW.restype = wintypes.BOOL
else:
    ctypes = None
    wintypes = None
    user32 = None
    shell32 = None


class NativeNotifier(INotifier):
    """Dispatches discreet native Windows notifications."""

    def __init__(self, hwnd: Optional[int] = None):
        self.hwnd = hwnd

    def notify(self, title: str, message: str, is_warning: bool = True) -> None:
        """Displays a native balloon notification asynchronously."""
        if sys.platform != "win32":
            logger.info(f"[Notification (Simulated)]: {title} - {message}")
            return

        def _show():
            try:
                nid = NOTIFYICONDATAW()
                nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
                nid.hWnd = self.hwnd or 0
                nid.uID = 1001
                nid.uFlags = NIF_INFO | NIF_TIP
                nid.szTip = "Aetheris InstantTrans"
                nid.szInfoTitle = title[:63]
                nid.szInfo = message[:255]
                nid.dwInfoFlags = NIIF_WARNING if is_warning else NIIF_INFO
                nid.uTimeoutOrVersion = 3000

                shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid))
                ctypes.windll.kernel32.Sleep(3000)
                shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(nid))
            except Exception as e:
                logger.debug(f"Native notification failed: {e}")

        t = threading.Thread(target=_show, daemon=True)
        t.start()


class HeadlessNotifier(INotifier):
    """In-memory event recorder for tests and non-Windows CI runners."""

    def __init__(self):
        self.notifications: List[Tuple[str, str, bool]] = []
        self._lock = threading.Lock()

    def notify(self, title: str, message: str, is_warning: bool = False) -> None:
        with self._lock:
            self.notifications.append((title, message, is_warning))
        logger.info(f"[Headless Notification]: [{title}] {message} (warning={is_warning})")

    def clear(self) -> None:
        with self._lock:
            self.notifications.clear()
