"""Base Interfaces and Models for Translation Subsystem

Defines ITranslationEngine, Circuit Breaker states, and request/response models.
Conforms to V1_1_HARDENING_BLUEPRINT.md Section 4.1.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class EngineHealth(Enum):
    """Circuit breaker health states."""
    CLOSED = "healthy"
    OPEN = "throttled"
    HALF_OPEN = "probing"


@dataclass(frozen=True)
class TranslationRequest:
    """Immutable translation request payload."""
    text: str
    source_lang: str = "auto"
    target_lang: str = "en"
    timeout_ms: int = 1500


@dataclass(frozen=True)
class TranslationResponse:
    """Comprehensive translation result with engine lineage and diagnostics."""
    success: bool
    translated_text: Optional[str] = None
    detected_source: Optional[str] = None
    engine_used: str = "unknown"
    latency_ms: float = 0.0
    error_message: Optional[str] = None
    is_rate_limited: bool = False


class ITranslationEngine(ABC):
    """Abstract contract for translation engines."""

    @property
    def name(self) -> str:
        """Unique identifier for this engine. Defaults to class name."""
        return self.__class__.__name__

    @abstractmethod
    def translate(self, request: TranslationRequest) -> TranslationResponse:
        """Executes translation query adhering to timeout constraints."""
        pass

    def is_available(self) -> bool:
        """Returns True if the engine is ready to accept requests."""
        return True


# Backward compatibility alias
ITranslationClient = ITranslationEngine
