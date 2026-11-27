"""Global Win32 Hotkey Listener

Registers system-wide hotkeys via RegisterHotKey and drives a dedicated
message pump loop with zero CPU load at idle.
Includes cross-platform stubbing for headless CI environments.
Conforms to V1_1_HARDENING_BLUEPRINT.md Section 3.3.
"""

import logging
import sys
import threading
from typing import Callable, List, Optional

from src.config import HotkeyConfig, DEFAULT_CONFIG

logger = logging.getLogger("InstantTrans.Hotkey")

if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32

    WM_HOTKEY = 0x0312
    WM_QUIT = 0x0012
    WM_USER = 0x0400
    WM_STOP_LISTENER = WM_USER + 1

    user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
    user32.RegisterHotKey.restype = wintypes.BOOL

    user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.UnregisterHotKey.restype = wintypes.BOOL

    user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
    user32.GetMessageW.restype = wintypes.BOOL

    user32.TranslateMessage.argtypes = [ctypes.POINTER(wintypes.MSG)]
    user32.TranslateMessage.restype = wintypes.BOOL

    user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
    user32.DispatchMessageW.restype = wintypes.LPARAM

    user32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user32.PostThreadMessageW.restype = wintypes.BOOL

    kernel32.GetCurrentThreadId.argtypes = []
    kernel32.GetCurrentThreadId.restype = wintypes.DWORD
else:
    ctypes = None
    wintypes = None
    user32 = None
    kernel32 = None


class GlobalHotkeyListener:
    """Manages system-wide hotkey registration and message pumping."""

    def __init__(
        self,
        callback: Callable[[], None],
        hotkeys: Optional[List[HotkeyConfig]] = None
    ):
        self.callback = callback
        self.hotkeys = hotkeys or [DEFAULT_CONFIG.primary_hotkey, DEFAULT_CONFIG.secondary_hotkey]
        self._thread: Optional[threading.Thread] = None
        self._thread_id: Optional[int] = None
        self._running = False
        self._paused = False
        self._lock = threading.Lock()
        self._ready_event = threading.Event()

    @property
    def is_paused(self) -> bool:
        with self._lock:
            return self._paused

    @property
    def is_running(self) -> bool:
        return self._running

    def set_paused(self, paused: bool) -> None:
        with self._lock:
            self._paused = paused
        logger.info(f"Hotkey listener state changed: paused={paused}")

    def start(self) -> bool:
        if self._running:
            return True

        if sys.platform != "win32":
            logger.info("Hotkey listener: Simulated mode (non-Windows system).")
            self._running = True
            return True

        self._running = True
        self._ready_event.clear()
        self._thread = threading.Thread(target=self._run_loop, name="HotkeyMessagePump", daemon=True)
        self._thread.start()

        ready = self._ready_event.wait(timeout=2.0)
        return ready

    def stop(self) -> None:
        if not self._running:
            return

        self._running = False
        if sys.platform == "win32" and self._thread_id:
            user32.PostThreadMessageW(self._thread_id, WM_STOP_LISTENER, 0, 0)
            user32.PostThreadMessageW(self._thread_id, WM_QUIT, 0, 0)

        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.0)
        self._thread = None
        self._thread_id = None

    def trigger_hotkey_manually(self) -> None:
        """Allows testing hotkey callbacks without OS message pump."""
        if not self.is_paused:
            self.callback()

    def _run_loop(self) -> None:
        self._thread_id = kernel32.GetCurrentThreadId()
        registered_ids: List[int] = []

        try:
            for hk in self.hotkeys:
                success = user32.RegisterHotKey(None, hk.id, hk.modifiers, hk.vk_code)
                if success:
                    registered_ids.append(hk.id)
                    logger.info(f"Registered hotkey {hk.name} (id={hk.id})")
                else:
                    logger.warning(f"Failed to register hotkey {hk.name} (id={hk.id}) - possibly occupied.")

            self._ready_event.set()

            msg = wintypes.MSG()
            while self._running:
                res = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
                if res == 0 or res == -1:
                    break

                if msg.message == WM_STOP_LISTENER:
                    break

                if msg.message == WM_HOTKEY:
                    if not self.is_paused:
                        threading.Thread(target=self.callback, daemon=True).start()

                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))

        finally:
            for hk_id in registered_ids:
                user32.UnregisterHotKey(None, hk_id)
            self._ready_event.set()
            self._running = False
            logger.info("Hotkey message pump stopped and hotkeys unregistered.")
