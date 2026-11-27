"""Google GTX Translation Engine (Primary Engine)

Uses public Google GTX endpoint with mirror fallback and HTTP 429 detection.
Conforms to V1_1_HARDENING_BLUEPRINT.md Section 3.1.
"""

import json
import logging
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import List, Optional, Tuple

from src.services.translator_base import ITranslationEngine, TranslationRequest, TranslationResponse

logger = logging.getLogger("InstantTrans.Translator.GTX")


class GoogleGtxEngine(ITranslationEngine):
    """Primary zero-key translation engine using Google GTX endpoint."""

    PRIMARY_ENDPOINT = "https://translate.googleapis.com/translate_a/single"
    FALLBACK_ENDPOINT = "https://translate.google.com/translate_a/single"
    USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

    def __init__(
        self,
        endpoint: Optional[str] = None,
        fallback_endpoint: Optional[str] = None,
        user_agent: Optional[str] = None
    ):
        self.endpoint = endpoint or self.PRIMARY_ENDPOINT
        self._fallback_endpoint = fallback_endpoint
        self.user_agent = user_agent or self.USER_AGENT

    @property
    def fallback_endpoint(self) -> str:
        if self._fallback_endpoint is not None:
            return self._fallback_endpoint
        return getattr(self, "FALLBACK_ENDPOINT", "https://translate.google.com/translate_a/single")

    @fallback_endpoint.setter
    def fallback_endpoint(self, value: str) -> None:
        self._fallback_endpoint = value

    @property
    def name(self) -> str:
        return "GoogleGTX"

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

        timeout_sec = max(request.timeout_ms / 1000.0, 0.4)
        start_time = time.perf_counter()

        params = {
            "client": "gtx",
            "sl": request.source_lang,
            "tl": request.target_lang,
            "dt": "t",
            "ie": "UTF-8",
            "oe": "UTF-8",
            "q": text
        }

        use_post = len(text) > 1500
        headers = {
            "User-Agent": self.user_agent,
            "Accept": "*/*"
        }

        fb_endpoint = self.fallback_endpoint
        endpoints_to_try = [self.endpoint]
        if self.endpoint != fb_endpoint:
            endpoints_to_try.append(fb_endpoint)

        last_error = None
        is_rate_limited = False

        for ep in endpoints_to_try:
            try:
                if use_post:
                    post_data = urllib.parse.urlencode(params).encode("utf-8")
                    req = urllib.request.Request(ep, data=post_data, headers=headers, method="POST")
                else:
                    url = f"{ep}?{urllib.parse.urlencode(params)}"
                    req = urllib.request.Request(url, headers=headers, method="GET")

                with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
                    raw_bytes = resp.read()
                    elapsed_ms = (time.perf_counter() - start_time) * 1000.0
                    parsed_json = json.loads(raw_bytes.decode("utf-8"))

                    translated_text, detected_lang = self._parse_gtx_response(parsed_json)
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
                    last_error = f"HTTP 429: Too Many Requests (Rate Limited)"
                    logger.warning(f"Google GTX HTTP 429 rate limit hit on {ep}")
                    break
                else:
                    last_error = f"HTTP {he.code}: {he.reason}"
                    logger.warning(f"Google GTX HTTP error on {ep}: {last_error}")
            except urllib.error.URLError as ue:
                last_error = f"Network unreachable: {ue.reason}"
                logger.warning(f"Google GTX network error on {ep}: {last_error}")
            except Exception as ex:
                last_error = f"Unexpected error: {str(ex)}"
                logger.warning(f"Google GTX unexpected error on {ep}: {last_error}")

        elapsed_ms = (time.perf_counter() - start_time) * 1000.0
        return TranslationResponse(
            success=False,
            translated_text=None,
            detected_source=None,
            engine_used=self.name,
            latency_ms=elapsed_ms,
            error_message=last_error or "Translation failed",
            is_rate_limited=is_rate_limited
        )

    def _parse_gtx_response(self, data: list) -> Tuple[str, Optional[str]]:
        if not isinstance(data, list) or not data:
            return "", None

        sentences: List[str] = []
        sentence_parts = data[0]
        if isinstance(sentence_parts, list):
            for part in sentence_parts:
                if isinstance(part, list) and len(part) > 0 and part[0]:
                    sentences.append(str(part[0]))

        full_translation = "".join(sentences)

        detected_lang = None
        if len(data) > 2 and isinstance(data[2], str):
            detected_lang = data[2]
        elif len(data) > 8 and isinstance(data[8], list) and len(data[8]) > 0 and isinstance(data[8][0], list) and len(data[8][0]) > 0:
            detected_lang = str(data[8][0][0])

        return full_translation, detected_lang
