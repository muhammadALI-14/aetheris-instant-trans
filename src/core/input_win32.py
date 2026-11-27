"""Native Windows Input Simulator using ctypes & SendInput

Dispatches high-precision keyboard events (Ctrl+C, Ctrl+V) with modifier release
safeguards and micro-delays. Conforms to V1_1_HARDENING_BLUEPRINT.md Section 3.3.
"""

import logging
import sys
import time

from src.core.interfaces import IInputSimulator

logger = logging.getLogger("InstantTrans.InputSimulator.Win32")

INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_EXTENDEDKEY = 0x0001

VK_CONTROL = 0x11
VK_MENU = 0x12  # Alt
VK_SHIFT = 0x10
VK_C = 0x43
VK_V = 0x56

# Guard ctypes Win32 calls
if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32

    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [
            ("wVk", wintypes.WORD),
            ("wScan", wintypes.WORD),
            ("dwFlags", wintypes.DWORD),
            ("time", wintypes.DWORD),
            ("dwExtraInfo", ctypes.c_ulonglong)
        ]

    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [
            ("dx", wintypes.LONG),
            ("dy", wintypes.LONG),
            ("mouseData", wintypes.DWORD),
            ("dwFlags", wintypes.DWORD),
            ("time", wintypes.DWORD),
            ("dwExtraInfo", ctypes.c_ulonglong)
        ]

    class HARDWAREINPUT(ctypes.Structure):
        _fields_ = [
            ("uMsg", wintypes.DWORD),
            ("wParamL", wintypes.WORD),
            ("wParamH", wintypes.WORD)
        ]

    class _INPUT_UNION(ctypes.Union):
        _fields_ = [
            ("ki", KEYBDINPUT),
            ("mi", MOUSEINPUT),
            ("hi", HARDWAREINPUT)
        ]

    class INPUT(ctypes.Structure):
        _fields_ = [
            ("type", wintypes.DWORD),
            ("u", _INPUT_UNION)
        ]

    user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
    user32.SendInput.restype = wintypes.UINT

    user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
    user32.GetAsyncKeyState.restype = wintypes.SHORT
else:
    ctypes = None
    wintypes = None
    user32 = None


class Win32InputSimulator(IInputSimulator):
    """Sends native keyboard inputs via Win32 SendInput API."""

    def __init__(self, modifier_release_delay_ms: int = 25, operation_delay_ms: int = 30):
        if sys.platform != "win32":
            raise RuntimeError("Win32InputSimulator can only be instantiated on Windows systems.")
        self.modifier_release_delay = modifier_release_delay_ms / 1000.0
        self.operation_delay = operation_delay_ms / 1000.0

    def _create_key_input(self, vk_code: int, key_up: bool = False) -> 'INPUT':
        flags = KEYEVENTF_KEYUP if key_up else 0
        inp = INPUT()
        inp.type = INPUT_KEYBOARD
        inp.u.ki.wVk = vk_code
        inp.u.ki.wScan = 0
        inp.u.ki.dwFlags = flags
        inp.u.ki.time = 0
        inp.u.ki.dwExtraInfo = 0
        return inp

    def release_physical_modifiers(self) -> None:
        """Releases physical modifiers (Ctrl, Alt, Shift) and trigger keys if held by the user."""
        modifiers = [VK_CONTROL, VK_MENU, VK_SHIFT, 0x20, 0x54]  # Ctrl, Alt, Shift, Space, T
        inputs = []
        for mod in modifiers:
            if user32.GetAsyncKeyState(mod) & 0x8000:
                inputs.append(self._create_key_input(mod, key_up=True))

        if inputs:
            n = len(inputs)
            arr = (INPUT * n)(*inputs)
            user32.SendInput(n, arr, ctypes.sizeof(INPUT))
            time.sleep(self.modifier_release_delay)

    def simulate_copy(self) -> bool:
        """Releases modifiers and sends Ctrl+C down and up with micro-delays."""
        self.release_physical_modifiers()

        # Step 1: Press Ctrl
        ctrl_down = (INPUT * 1)(self._create_key_input(VK_CONTROL, key_up=False))
        user32.SendInput(1, ctrl_down, ctypes.sizeof(INPUT))
        time.sleep(0.01)

        # Step 2: Press C
        c_down = (INPUT * 1)(self._create_key_input(VK_C, key_up=False))
        user32.SendInput(1, c_down, ctypes.sizeof(INPUT))
        time.sleep(0.01)

        # Step 3: Release C
        c_up = (INPUT * 1)(self._create_key_input(VK_C, key_up=True))
        user32.SendInput(1, c_up, ctypes.sizeof(INPUT))
        time.sleep(0.01)

        # Step 4: Release Ctrl
        ctrl_up = (INPUT * 1)(self._create_key_input(VK_CONTROL, key_up=True))
        sent = user32.SendInput(1, ctrl_up, ctypes.sizeof(INPUT))
        time.sleep(self.operation_delay)
        return bool(sent)

    def simulate_paste(self) -> bool:
        """Releases modifiers and sends Ctrl+V down and up with micro-delays."""
        self.release_physical_modifiers()

        # Step 1: Press Ctrl
        ctrl_down = (INPUT * 1)(self._create_key_input(VK_CONTROL, key_up=False))
        user32.SendInput(1, ctrl_down, ctypes.sizeof(INPUT))
        time.sleep(0.01)

        # Step 2: Press V
        v_down = (INPUT * 1)(self._create_key_input(VK_V, key_up=False))
        user32.SendInput(1, v_down, ctypes.sizeof(INPUT))
        time.sleep(0.01)

        # Step 3: Release V
        v_up = (INPUT * 1)(self._create_key_input(VK_V, key_up=True))
        user32.SendInput(1, v_up, ctypes.sizeof(INPUT))
        time.sleep(0.01)

        # Step 4: Release Ctrl
        ctrl_up = (INPUT * 1)(self._create_key_input(VK_CONTROL, key_up=True))
        sent = user32.SendInput(1, ctrl_up, ctypes.sizeof(INPUT))
        time.sleep(self.operation_delay)
        return bool(sent)


# Backwards compatibility alias
NativeInputSimulator = Win32InputSimulator
