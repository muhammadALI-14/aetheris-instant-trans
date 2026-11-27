"""Platform Abstraction Layer Factory (PlatformFactory)

Provides automatic runtime OS detection and driver instantiation:
- Windows: Native Win32 drivers (ctypes.windll).
- Linux / macOS / Headless CI: Pure Python mock drivers (zero ctypes errors).
Conforms to V1_1_HARDENING_BLUEPRINT.md Section 3.3.
"""

import sys
from typing import Optional

from src.core.interfaces import IClipboardEngine, IInputSimulator, INotifier


class PlatformFactory:
    """Factory determining concrete subsystem drivers based on OS environment."""

    @staticmethod
    def is_windows() -> bool:
        return sys.platform == "win32"

    @classmethod
    def get_clipboard_engine(
        cls,
        force_mock: bool = False,
        lock_retries: int = 5,
        retry_delay_ms: int = 10
    ) -> IClipboardEngine:
        """Returns Win32ClipboardEngine on Windows, MockClipboardEngine on Linux/macOS/CI."""
        if force_mock or not cls.is_windows():
            from src.core.clipboard_mock import MockClipboardEngine
            return MockClipboardEngine()

        from src.core.clipboard_win32 import Win32ClipboardEngine
        return Win32ClipboardEngine(lock_retries=lock_retries, retry_delay_ms=retry_delay_ms)

    @classmethod
    def get_input_simulator(
        cls,
        clipboard: Optional[IClipboardEngine] = None,
        force_mock: bool = False,
        modifier_release_delay_ms: int = 25,
        operation_delay_ms: int = 30
    ) -> IInputSimulator:
        """Returns Win32InputSimulator on Windows, MockInputSimulator on Linux/macOS/CI."""
        if force_mock or not cls.is_windows():
            from src.core.input_mock import MockInputSimulator
            return MockInputSimulator(clipboard=clipboard)

        from src.core.input_win32 import Win32InputSimulator
        return Win32InputSimulator(
            modifier_release_delay_ms=modifier_release_delay_ms,
            operation_delay_ms=operation_delay_ms
        )

    @classmethod
    def get_notifier(cls, force_mock: bool = False) -> INotifier:
        """Returns NativeNotifier on Windows, HeadlessNotifier on Linux/macOS/CI."""
        if force_mock or not cls.is_windows():
            from src.services.notifier import HeadlessNotifier
            return HeadlessNotifier()

        from src.services.notifier import NativeNotifier
        return NativeNotifier()
