"""Cross-Platform Mock Input Simulator for Testing & Headless Runners

Implements IInputSimulator with zero OS dependencies for Linux, macOS, and Windows CI.
Conforms to V1_1_HARDENING_BLUEPRINT.md Section 3.3.
"""

from typing import Optional
from src.core.interfaces import IInputSimulator, IClipboardEngine


class MockInputSimulator(IInputSimulator):
    """In-memory mock input simulator."""

    def __init__(
        self,
        clipboard: Optional[IClipboardEngine] = None,
        mock_selected_text: Optional[str] = None
    ):
        self.clipboard = clipboard
        self.mock_selected_text = mock_selected_text
        self.copy_count: int = 0
        self.paste_count: int = 0
        self.modifier_release_count: int = 0

    def release_physical_modifiers(self) -> None:
        self.modifier_release_count += 1

    def simulate_copy(self) -> bool:
        self.copy_count += 1
        self.release_physical_modifiers()
        if self.clipboard is not None and self.mock_selected_text is not None:
            self.clipboard.set_unicode_text(self.mock_selected_text)
        return True

    def simulate_paste(self) -> bool:
        self.paste_count += 1
        self.release_physical_modifiers()
        return True
