"""Lingva Translate Engine (Tertiary Fallback Engine)

Decentralized, open-source Google Translate proxy architecture.
Conforms to V1_1_HARDENING_BLUEPRINT.md Section 3.1.
"""

import json
import logging
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Optional, Sequence

from src.services.translator_base import ITranslationEngine, TranslationRequest, TranslationResponse

logger = logging.getLogger("InstantTrans.Translator.Lingva")


class LingvaEngine(ITranslationEngine):
    """Tertiary zero-cost translation engine using Lingva decentralized mirrors."""

    DEFAULT_MIRRORS = (
        "https://lingva.ml/api/v1",
        "https://translate.plausibility.cloud/api/v1",
        "https://lingva.thedaviddelta.com/api/v1"
    )
    USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

    def __init__(
        self,
        mirrors: Optional[Sequence[str]] = None,
        user_agent: Optional[str] = None
    ):
        self.mirrors = tuple(mirrors) if mirrors else self.DEFAULT_MIRRORS
        self.user_agent = user_agent or self.USER_AGENT

    @property
    def name(self) -> str:
        return "Lingva"

    def translate(self, request: TranslationRequest) -> TranslationResponse:
        text = request.text
        if not text or not text.strip():
            return TranslationResponse(
                success=True,
                translated_text="",
                detected_source=request.source_lang,
                engine_used=self.name,
                latency_ms=0.0
            )

        timeout_sec = max(request.timeout_ms / 1000.0, 0.5)
        start_time = time.perf_counter()

        sl = "auto" if request.source_lang == "auto" else request.source_lang
        tl = request.target_lang
        encoded_q = urllib.parse.quote(text, safe="")

        headers = {
            "User-Agent": self.user_agent,
            "Accept": "application/json"
        }

        last_error = None
        is_rate_limited = False

        for mirror in self.mirrors:
            try:
                url = f"{mirror.rstrip('/')}/{sl}/{tl}/{encoded_q}"
                req = urllib.request.Request(url, headers=headers, method="GET")

                with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
                    raw_bytes = resp.read()
                    elapsed_ms = (time.perf_counter() - start_time) * 1000.0
                    data = json.loads(raw_bytes.decode("utf-8"))

                    translated_text = data.get("translation")
                    detected_lang = None
                    if "info" in data and isinstance(data["info"], dict):
                        detected_lang = data["info"].get("detectedSource")

                    if translated_text is not None:
                        return TranslationResponse(
                            success=True,
                            translated_text=translated_text,
                            detected_source=detected_lang or request.source_lang,
                            engine_used=self.name,
                            latency_ms=elapsed_ms
                        )
            except urllib.error.HTTPError as he:
                if he.code == 429:
                    is_rate_limited = True
                    last_error = f"HTTP 429 on {mirror}: Rate Limited"
                else:
                    last_error = f"HTTP {he.code} on {mirror}: {he.reason}"
            except Exception as ex:
                last_error = f"Error on {mirror}: {str(ex)}"

        elapsed_ms = (time.perf_counter() - start_time) * 1000.0
        return TranslationResponse(
            success=False,
            engine_used=self.name,
            latency_ms=elapsed_ms,
            error_message=last_error or "All Lingva mirrors failed",
            is_rate_limited=is_rate_limited
        )
