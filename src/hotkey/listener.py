"""Global Win32 Hotkey Listener

Registers system-wide hotkeys via RegisterHotKey and drives a dedicated
message pump loop with zero CPU load at idle.
Conforms to SYSTEM_BLUEPRINT.md Section 4.1.
"""

import ctypes
from ctypes import wintypes
import logging
import threading
import time
from typing import Callable, Dict, List, Optional

from src.config import HotkeyConfig, DEFAULT_CONFIG

logger = logging.getLogger("InstantTrans.Hotkey")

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
        """Toggles active/paused state."""
        with self._lock:
            self._paused = paused
        logger.info(f"Hotkey listener state changed: paused={paused}")

    def start(self) -> bool:
        """Starts the hotkey listener thread and waits until registered."""
        if self._running:
            return True

        self._running = True
        self._ready_event.clear()
        self._thread = threading.Thread(target=self._run_loop, name="HotkeyMessagePump", daemon=True)
        self._thread.start()

        # Wait for thread to register hotkeys
        ready = self._ready_event.wait(timeout=2.0)
        return ready

    def stop(self) -> None:
        """Signals the message pump to exit and cleans up registrations."""
        if not self._running:
            return

        self._running = False
        if self._thread_id:
            user32.PostThreadMessageW(self._thread_id, WM_STOP_LISTENER, 0, 0)
            user32.PostThreadMessageW(self._thread_id, WM_QUIT, 0, 0)

        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.0)
        self._thread = None
        self._thread_id = None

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
                # GetMessage blocks until a message is posted to this thread
                res = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
                if res == 0 or res == -1:  # WM_QUIT or error
                    break

                if msg.message == WM_STOP_LISTENER:
                    break

                if msg.message == WM_HOTKEY:
                    if not self.is_paused:
                        # Dispatch callback asynchronously so message pump never blocks
                        threading.Thread(target=self.callback, daemon=True).start()

                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))

        finally:
            for hk_id in registered_ids:
                user32.UnregisterHotKey(None, hk_id)
            self._ready_event.set()
            self._running = False
            logger.info("Hotkey message pump stopped and hotkeys unregistered.")
