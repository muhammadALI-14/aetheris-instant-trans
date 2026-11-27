"""MyMemory Translation Engine (Secondary Fallback Engine)

Zero-key public translation API (5,000 words/day free quota).
Conforms to V1_1_HARDENING_BLUEPRINT.md Section 3.1.
"""

import html
import json
import logging
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Optional

from src.services.translator_base import ITranslationEngine, TranslationRequest, TranslationResponse

logger = logging.getLogger("InstantTrans.Translator.MyMemory")


class MyMemoryEngine(ITranslationEngine):
    """Secondary zero-cost translation engine using MyMemory API."""

    ENDPOINT = "https://api.mymemory.translated.net/get"
    USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

    def __init__(self, endpoint: Optional[str] = None, user_agent: Optional[str] = None):
        self.endpoint = endpoint or self.ENDPOINT
        self.user_agent = user_agent or self.USER_AGENT

    @property
    def name(self) -> str:
        return "MyMemory"

    def _resolve_lang_pair(self, source_lang: str, target_lang: str, text: str) -> str:
        """MyMemory requires explicit langpair. If 'auto', detects Arabic characters."""
        if source_lang == "auto":
            # Check for Arabic unicode range: \u0600-\u06FF
            has_arabic = bool(re.search(r"[\u0600-\u06FF]", text))
            source_lang = "ar" if has_arabic else "ar"
        return f"{source_lang}|{target_lang}"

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

        langpair = self._resolve_lang_pair(request.source_lang, request.target_lang, text)
        params = {
            "q": text,
            "langpair": langpair
        }

        url = f"{self.endpoint}?{urllib.parse.urlencode(params)}"
        headers = {
            "User-Agent": self.user_agent,
            "Accept": "application/json"
        }

        try:
            req = urllib.request.Request(url, headers=headers, method="GET")
            with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
                raw_bytes = resp.read()
                elapsed_ms = (time.perf_counter() - start_time) * 1000.0
                data = json.loads(raw_bytes.decode("utf-8"))

                # Check MyMemory status code in body
                response_status = data.get("responseStatus")
                if response_status == 429:
                    return TranslationResponse(
                        success=False,
                        engine_used=self.name,
                        latency_ms=elapsed_ms,
                        error_message="MyMemory HTTP 429: Daily rate limit reached",
                        is_rate_limited=True
                    )

                response_data = data.get("responseData", {})
                raw_translated = response_data.get("translatedText")

                if raw_translated is not None:
                    # MyMemory often returns HTML-escaped text (e.g. &#39;)
                    clean_text = html.unescape(raw_translated)
                    return TranslationResponse(
                        success=True,
                        translated_text=clean_text,
                        detected_source=langpair.split("|")[0],
                        engine_used=self.name,
                        latency_ms=elapsed_ms
                    )

                return TranslationResponse(
                    success=False,
                    engine_used=self.name,
                    latency_ms=elapsed_ms,
                    error_message=f"MyMemory invalid response payload: {data.get('responseDetails', 'No details')}"
                )

        except urllib.error.HTTPError as he:
            elapsed_ms = (time.perf_counter() - start_time) * 1000.0
            is_429 = he.code == 429
            return TranslationResponse(
                success=False,
                engine_used=self.name,
                latency_ms=elapsed_ms,
                error_message=f"HTTP {he.code}: {he.reason}",
                is_rate_limited=is_429
            )
        except Exception as ex:
            elapsed_ms = (time.perf_counter() - start_time) * 1000.0
            return TranslationResponse(
                success=False,
                engine_used=self.name,
                latency_ms=elapsed_ms,
                error_message=str(ex)
            )
