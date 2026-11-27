"""Translation Service Module Entrypoint & Backward-Compatibility Layer

Re-exports translation engines, models, and router for seamless interoperability.
Conforms to V1_1_HARDENING_BLUEPRINT.md Section 4.
"""

from src.services.translator_base import (
    EngineHealth,
    ITranslationEngine,
    ITranslationClient,
    TranslationRequest,
    TranslationResponse,
)
from src.services.translator_gtx import GoogleGtxEngine
from src.services.translator_mymemory import MyMemoryEngine
from src.services.translator_lingva import LingvaEngine
from src.services.translator_router import CompositeTranslationRouter, calculate_jitter_backoff

# Backwards compatibility alias
GoogleGtxTranslator = GoogleGtxEngine

__all__ = [
    "EngineHealth",
    "ITranslationEngine",
    "ITranslationClient",
    "TranslationRequest",
    "TranslationResponse",
    "GoogleGtxEngine",
    "GoogleGtxTranslator",
    "MyMemoryEngine",
    "LingvaEngine",
    "CompositeTranslationRouter",
    "calculate_jitter_backoff"
]
