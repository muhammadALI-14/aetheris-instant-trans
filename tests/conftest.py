"""Cross-Platform Test Fixtures & Configurations

Provides reusable mock fixtures and sample datasets for unit and integration testing.
Conforms to V1_1_HARDENING_BLUEPRINT.md Section 5.
"""

from typing import List, Tuple
from src.core.clipboard_mock import MockClipboardEngine
from src.core.input_mock import MockInputSimulator
from src.services.notifier import HeadlessNotifier
from src.services.translator_base import (
    ITranslationEngine,
    TranslationRequest,
    TranslationResponse,
)

SAMPLE_ARABIC_TEXT = "الترجمة الفورية السحرية من أثيريس"
EXPECTED_ENGLISH_TEXT = "Aetheris Magic Instant Translation"


class ControllableMockTranslator(ITranslationEngine):
    """Mock translator with deterministic responses, error injection, and rate limiting."""

    def __init__(
        self,
        name: str = "MockEngine",
        canned_translation: str = EXPECTED_ENGLISH_TEXT,
        fail_with_429: bool = False,
        fail_with_network_error: bool = False,
        latency_ms: float = 12.0
    ):
        self._name = name
        self.canned_translation = canned_translation
        self.fail_with_429 = fail_with_429
        self.fail_with_network_error = fail_with_network_error
        self.latency_ms = latency_ms
        self.call_count = 0

    @property
    def name(self) -> str:
        return self._name

    def translate(self, request: TranslationRequest) -> TranslationResponse:
        self.call_count += 1
        if self.fail_with_429:
            return TranslationResponse(
                success=False,
                engine_used=self._name,
                latency_ms=self.latency_ms,
                error_message="HTTP 429: Too Many Requests",
                is_rate_limited=True
            )
        if self.fail_with_network_error:
            return TranslationResponse(
                success=False,
                engine_used=self._name,
                latency_ms=self.latency_ms,
                error_message="Network connection timed out",
                is_rate_limited=False
            )
        return TranslationResponse(
            success=True,
            translated_text=self.canned_translation,
            detected_source="ar",
            engine_used=self._name,
            latency_ms=self.latency_ms
        )
