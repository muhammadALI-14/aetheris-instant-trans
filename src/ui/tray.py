"""Windows System Tray Manager (Pure Win32 / ctypes)

Implements system tray icon with active/paused toggle, status display,
and clean termination. Zero 3rd-party GUI framework dependencies.
Conforms to SYSTEM_BLUEPRINT.md Section 5.
"""

import ctypes
from ctypes import wintypes
import logging
import threading
import time
from typing import Callable, Optional

logger = logging.getLogger("InstantTrans.Tray")

user32 = ctypes.windll.user32
shell32 = ctypes.windll.shell32
kernel32 = ctypes.windll.kernel32
gdi32 = ctypes.windll.gdi32

# Win32 Constants
NIM_ADD = 0x00000000
NIM_MODIFY = 0x00000001
NIM_DELETE = 0x00000002

NIF_MESSAGE = 0x00000001
NIF_ICON = 0x00000002
NIF_TIP = 0x00000004
NIF_INFO = 0x00000010

WM_USER = 0x0400
WM_TRAYICON = WM_USER + 20
WM_COMMAND = 0x0111
WM_DESTROY = 0x0002
WM_CLOSE = 0x0010
WM_RBUTTONUP = 0x0205
WM_LBUTTONUP = 0x0202

MF_STRING = 0x00000000
MF_SEPARATOR = 0x00000800
MF_CHECKED = 0x00000008
MF_UNCHECKED = 0x00000000
MF_GRAYED = 0x00000001
MF_DISABLED = 0x00000002

TPM_BOTTOMALIGN = 0x0020
TPM_LEFTALIGN = 0x0000
TPM_RIGHTBUTTON = 0x0002

IMAGE_ICON = 1
LR_LOADFROMFILE = 0x00000010
LR_DEFAULTSIZE = 0x00000040

ID_TRAY_TITLE = 2001
ID_TRAY_TOGGLE = 2002
ID_TRAY_SHORTCUT = 2003
ID_TRAY_EXIT = 2004

WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_longlong, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)

class WNDCLASSW(ctypes.Structure):
    _fields_ = [
        ("style", wintypes.UINT),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HICON),
        ("hCursor", wintypes.HANDLE),
        ("hbrBackground", wintypes.HBRUSH),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR)
    ]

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

user32.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASSW)]
user32.RegisterClassW.restype = wintypes.ATOM

user32.CreateWindowExW.argtypes = [
    wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID
]
user32.CreateWindowExW.restype = wintypes.HWND

user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.DefWindowProcW.restype = ctypes.c_longlong

user32.DestroyWindow.argtypes = [wintypes.HWND]
user32.DestroyWindow.restype = wintypes.BOOL

user32.CreatePopupMenu.argtypes = []
user32.CreatePopupMenu.restype = wintypes.HMENU

user32.AppendMenuW.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_uint64, wintypes.LPCWSTR]
user32.AppendMenuW.restype = wintypes.BOOL

user32.DestroyMenu.argtypes = [wintypes.HMENU]
user32.DestroyMenu.restype = wintypes.BOOL

user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.SetForegroundWindow.restype = wintypes.BOOL

user32.TrackPopupMenuEx.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.HWND, ctypes.c_void_p]
user32.TrackPopupMenuEx.restype = wintypes.BOOL

user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.PostMessageW.restype = wintypes.BOOL

user32.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
user32.GetCursorPos.restype = wintypes.BOOL

shell32.Shell_NotifyIconW.argtypes = [wintypes.DWORD, ctypes.POINTER(NOTIFYICONDATAW)]
shell32.Shell_NotifyIconW.restype = wintypes.BOOL


def create_solid_color_icon(is_active: bool) -> wintypes.HICON:
    """Creates a 16x16 icon programmatically (Green = Active, Gray = Paused)."""
    hdc = user32.GetDC(None)
    hdc_mem = gdi32.CreateCompatibleDC(hdc)

    width = 16
    height = 16
    h_bmp = gdi32.CreateCompatibleBitmap(hdc, width, height)
    h_old = gdi32.SelectObject(hdc_mem, h_bmp)

    # Color: Green (0x00FF00) for Active, Gray (0x808080) for Paused
    color = 0x0022C55E if is_active else 0x0064748B  # Emerald green vs Slate gray
    brush = gdi32.CreateSolidBrush(color)
    rect = (wintypes.RECT)(0, 0, width, height)
    user32.FillRect(hdc_mem, ctypes.byref(rect), brush)
    gdi32.DeleteObject(brush)

    # Mask bitmap (fully opaque)
    h_mask = gdi32.CreateBitmap(width, height, 1, 1, None)

    class ICONINFO(ctypes.Structure):
        _fields_ = [
            ("fIcon", wintypes.BOOL),
            ("xHotspot", wintypes.DWORD),
            ("yHotspot", wintypes.DWORD),
            ("hbmMask", wintypes.HBITMAP),
            ("hbmColor", wintypes.HBITMAP)
        ]

    ii = ICONINFO()
    ii.fIcon = True
    ii.xHotspot = 0
    ii.yHotspot = 0
    ii.hbmMask = h_mask
    ii.hbmColor = h_bmp

    h_icon = user32.CreateIconIndirect(ctypes.byref(ii))

    # Cleanup GDI handles
    gdi32.SelectObject(hdc_mem, h_old)
    gdi32.DeleteObject(h_bmp)
    gdi32.DeleteObject(h_mask)
    gdi32.DeleteDC(hdc_mem)
    user32.ReleaseDC(None, hdc)

    return h_icon


class SystemTrayManager:
    """Native Windows System Tray Icon and Context Menu."""

    def __init__(
        self,
        on_toggle_active: Callable[[bool], None],
        on_exit: Callable[[], None],
        initial_active: bool = True
    ):
        self.on_toggle_active = on_toggle_active
        self.on_exit = on_exit
        self.is_active = initial_active
        self.hwnd: Optional[int] = None
        self._thread: Optional[threading.Thread] = None
        self._running = False
        self._wndproc = WNDPROC(self._window_proc)
        self.icon_active = create_solid_color_icon(True)
        self.icon_paused = create_solid_color_icon(False)

    def start(self) -> None:
        """Starts the tray icon window and message pump in a background thread."""
        self._running = True
        self._thread = threading.Thread(target=self._run_tray_loop, name="SystemTrayThread", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Destroys the tray icon and window."""
        self._running = False
        if self.hwnd:
            nid = NOTIFYICONDATAW()
            nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
            nid.hWnd = self.hwnd
            nid.uID = 1
            shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(nid))
            user32.PostMessageW(self.hwnd, WM_CLOSE, 0, 0)

    def set_active_state(self, is_active: bool) -> None:
        """Updates internal status and icon state in tray."""
        self.is_active = is_active
        if not self.hwnd:
            return

        nid = NOTIFYICONDATAW()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        nid.hWnd = self.hwnd
        nid.uID = 1
        nid.uFlags = NIF_ICON | NIF_TIP
        nid.hIcon = self.icon_active if self.is_active else self.icon_paused
        status_text = "Active" if self.is_active else "Paused"
        nid.szTip = f"Aetheris InstantTrans ({status_text})"
        shell32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(nid))

    def _run_tray_loop(self) -> None:
        class_name = f"AetherisInstantTransTray_{int(time.time())}"
        h_instance = kernel32.GetModuleHandleW(None)

        wnd_class = WNDCLASSW()
        wnd_class.style = 0
        wnd_class.lpfnWndProc = self._wndproc
        wnd_class.cbClsExtra = 0
        wnd_class.cbWndExtra = 0
        wnd_class.hInstance = h_instance
        wnd_class.hIcon = self.icon_active
        wnd_class.hCursor = None
        wnd_class.hbrBackground = None
        wnd_class.lpszMenuName = None
        wnd_class.lpszClassName = class_name

        user32.RegisterClassW(ctypes.byref(wnd_class))

        self.hwnd = user32.CreateWindowExW(
            0, class_name, "InstantTransTrayHidden", 0,
            0, 0, 0, 0,
            None, None, h_instance, None
        )

        # Add tray icon
        nid = NOTIFYICONDATAW()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        nid.hWnd = self.hwnd
        nid.uID = 1
        nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP
        nid.uCallbackMessage = WM_TRAYICON
        nid.hIcon = self.icon_active if self.is_active else self.icon_paused
        nid.szTip = "Aetheris InstantTrans (Active)"

        shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid))

        msg = wintypes.MSG()
        while self._running:
            res = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
            if res == 0 or res == -1:
                break
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))

    def _show_menu(self) -> None:
        h_menu = user32.CreatePopupMenu()
        user32.AppendMenuW(h_menu, MF_STRING | MF_DISABLED, ID_TRAY_TITLE, "Aetheris InstantTrans (v1.0)")
        user32.AppendMenuW(h_menu, MF_SEPARATOR, 0, "")

        toggle_flags = MF_STRING | (MF_CHECKED if self.is_active else MF_UNCHECKED)
        toggle_label = "[✓] Active" if self.is_active else "[ ] Pause Hotkey"
        user32.AppendMenuW(h_menu, toggle_flags, ID_TRAY_TOGGLE, toggle_label)

        user32.AppendMenuW(h_menu, MF_STRING | MF_DISABLED, ID_TRAY_SHORTCUT, "Shortcut: Ctrl+Alt+Space")
        user32.AppendMenuW(h_menu, MF_SEPARATOR, 0, "")
        user32.AppendMenuW(h_menu, MF_STRING, ID_TRAY_EXIT, "Exit")

        pt = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        user32.SetForegroundWindow(self.hwnd)
        user32.TrackPopupMenuEx(h_menu, TPM_BOTTOMALIGN | TPM_LEFTALIGN | TPM_RIGHTBUTTON, pt.x, pt.y, self.hwnd, None)
        user32.DestroyMenu(h_menu)

    def _window_proc(self, hwnd: int, msg: int, wparam: int, lparam: int) -> int:
        if msg == WM_TRAYICON:
            if lparam == WM_RBUTTONUP:
                self._show_menu()
                return 0
            elif lparam == WM_LBUTTONUP:
                # Left click toggles active state
                new_state = not self.is_active
                self.set_active_state(new_state)
                self.on_toggle_active(new_state)
                return 0

        elif msg == WM_COMMAND:
            cmd = wparam & 0xFFFF
            if cmd == ID_TRAY_TOGGLE:
                new_state = not self.is_active
                self.set_active_state(new_state)
                self.on_toggle_active(new_state)
                return 0
            elif cmd == ID_TRAY_EXIT:
                self.stop()
                self.on_exit()
                return 0

        elif msg == WM_DESTROY:
            user32.PostQuitMessage(0)
            return 0

        return user32.DefWindowProcW(hwnd, msg, wparam, lparam)
