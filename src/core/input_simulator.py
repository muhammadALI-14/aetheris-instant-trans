"""Input simulator module entrypoint and backward-compatibility router.

Re-exports input simulator implementations cleanly.
"""

import sys
from src.core.interfaces import IInputSimulator

if sys.platform == "win32":
    from src.core.input_win32 import Win32InputSimulator, NativeInputSimulator
else:
    from src.core.input_mock import MockInputSimulator as NativeInputSimulator
    Win32InputSimulator = NativeInputSimulator

__all__ = ["IInputSimulator", "Win32InputSimulator", "NativeInputSimulator"]
