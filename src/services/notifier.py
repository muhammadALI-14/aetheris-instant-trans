"""Native Windows Toast / Balloon Notifier

Delivers non-intrusive feedback when translation fails or network drops.
Conforms to AC-05 without adding third-party bloat.
"""

import ctypes
from ctypes import wintypes
import logging
import threading
from typing import Optional

logger = logging.getLogger("InstantTrans.Notifier")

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


class NativeNotifier:
    """Dispatches discreet native Windows notifications."""

    def __init__(self, hwnd: Optional[int] = None):
        self.hwnd = hwnd

    def notify(self, title: str, message: str, is_warning: bool = True) -> None:
        """Displays a native balloon notification asynchronously."""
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

                # Attempt notification
                shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid))
                # Delete after display
                ctypes.windll.kernel32.Sleep(3000)
                shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(nid))
            except Exception as e:
                logger.debug(f"Native notification failed: {e}")

        t = threading.Thread(target=_show, daemon=True)
        t.start()
