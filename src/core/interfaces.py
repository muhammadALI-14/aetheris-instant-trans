"""Platform Abstraction Layer (PAL) - Core Interfaces

Defines OS-agnostic contracts for Clipboard, Input Simulation, and Notifications.
Conforms to V1_1_HARDENING_BLUEPRINT.md Section 3.3.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, Tuple, Union, List


@dataclass(frozen=True)
class ClipboardSnapshot:
    """Immutable snapshot of clipboard formats and sequence number."""
    formats: Tuple[Tuple[int, bytes], ...]
    sequence_number: int

    def __iter__(self):
        """Allows iterating over (format, bytes) tuples for backwards compatibility."""
        return iter(self.formats)

    def __len__(self):
        return len(self.formats)

    def __getitem__(self, index):
        return self.formats[index]


class IClipboardEngine(ABC):
    """Abstract contract for system clipboard interactions."""

    @abstractmethod
    def capture_snapshot(self) -> ClipboardSnapshot:
        """Captures atomic snapshot of all formats currently on clipboard."""
        pass

    @abstractmethod
    def restore_snapshot(self, snapshot: Union[ClipboardSnapshot, List[Tuple[int, bytes]]]) -> bool:
        """Restores previous clipboard formats completely."""
        pass

    @abstractmethod
    def get_unicode_text(self) -> Optional[str]:
        """Reads CF_UNICODETEXT / UTF-8 string without mutating clipboard."""
        pass

    @abstractmethod
    def set_unicode_text(self, text: str) -> bool:
        """Replaces clipboard content with target Unicode string."""
        pass

    @abstractmethod
    def get_sequence_number(self) -> int:
        """Returns clipboard sequence / mutation counter."""
        pass


class IInputSimulator(ABC):
    """Abstract contract for keyboard and mouse input simulation."""

    @abstractmethod
    def release_physical_modifiers(self) -> None:
        """Releases physical Ctrl, Alt, Shift keys if held."""
        pass

    @abstractmethod
    def simulate_copy(self) -> bool:
        """Dispatches Ctrl+C sequence."""
        pass

    @abstractmethod
    def simulate_paste(self) -> bool:
        """Dispatches Ctrl+V sequence."""
        pass


class INotifier(ABC):
    """Abstract contract for desktop and system notifications."""

    @abstractmethod
    def notify(self, title: str, message: str, is_warning: bool = False) -> None:
        """Dispatches non-blocking desktop notification."""
        pass
