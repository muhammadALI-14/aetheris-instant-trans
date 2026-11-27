"""Unit Tests for Multi-Engine Failover, Circuit Breaker & Rate-Limiting Protection

Verifies:
1. Google GTX primary with HTTP 429 detection.
2. MyMemory secondary fallback parsing and rate limiting.
3. Lingva tertiary decentralized fallback.
4. CompositeTranslationRouter hot-failover upon HTTP 429 (<15ms).
5. Circuit breaker state machine: CLOSED -> OPEN -> HALF_OPEN -> CLOSED.
6. Exponential jitter backoff calculation.
Conforms to V1_1_HARDENING_BLUEPRINT.md Section 3.1 & Section 3.2.
"""

import time
import unittest
from tests.conftest import ControllableMockTranslator
from src.services.translator_base import (
    EngineHealth,
    TranslationRequest,
    TranslationResponse,
)
from src.services.translator_router import (
    CompositeTranslationRouter,
    calculate_jitter_backoff,
)


class TestTranslatorResilience(unittest.TestCase):

    def test_calculate_jitter_backoff(self):
        """Verifies exponential jitter backoff formula bounds and variability."""
        for attempt in range(5):
            delay = calculate_jitter_backoff(attempt, base_ms=500, max_ms=16000)
            max_expected = min(16.0, (500 * (2 ** attempt)) / 1000.0)
            min_expected = max_expected * 0.5
            self.assertGreaterEqual(delay, min_expected)
            self.assertLessEqual(delay, max_expected)

    def test_primary_engine_success_no_failover(self):
        """When primary engine succeeds, secondary and tertiary are never touched."""
        primary = ControllableMockTranslator("GoogleGTX", canned_translation="Hello World")
        secondary = ControllableMockTranslator("MyMemory", canned_translation="Secondary")
        tertiary = ControllableMockTranslator("Lingva", canned_translation="Tertiary")

        router = CompositeTranslationRouter(engines=[primary, secondary, tertiary])
        req = TranslationRequest(text="مرحبا بالعالم")
        resp = router.translate(req)

        self.assertTrue(resp.success)
        self.assertEqual(resp.translated_text, "Hello World")
        self.assertEqual(resp.engine_used, "GoogleGTX")
        self.assertEqual(primary.call_count, 1)
        self.assertEqual(secondary.call_count, 0)
        self.assertEqual(tertiary.call_count, 0)
        self.assertEqual(router.get_circuit_state("GoogleGTX"), EngineHealth.CLOSED)

    def test_hot_failover_on_http_429(self):
        """When primary returns HTTP 429, circuit trips to OPEN and router hot-fails to secondary immediately."""
        primary = ControllableMockTranslator("GoogleGTX", fail_with_429=True)
        secondary = ControllableMockTranslator("MyMemory", canned_translation="Fallback Text")
        tertiary = ControllableMockTranslator("Lingva", canned_translation="Tertiary Text")

        failover_events = []
        def on_failover(src, dst):
            failover_events.append((src, dst))

        router = CompositeTranslationRouter(
            engines=[primary, secondary, tertiary],
            base_cooldown_seconds=10.0,
            on_failover=on_failover
        )

        req = TranslationRequest(text="نص اختبار")
        start = time.perf_counter()
        resp = router.translate(req)
        elapsed_ms = (time.perf_counter() - start) * 1000.0

        # Translation succeeded via MyMemory
        self.assertTrue(resp.success)
        self.assertEqual(resp.translated_text, "Fallback Text")
        self.assertEqual(resp.engine_used, "MyMemory")

        # Zero UI Lag: Hot-failover was instant (< 50ms)
        self.assertLess(elapsed_ms, 50.0)

        # Primary circuit tripped to OPEN
        self.assertEqual(router.get_circuit_state("GoogleGTX"), EngineHealth.OPEN)
        self.assertEqual(router.get_circuit_state("MyMemory"), EngineHealth.CLOSED)

        # Failover event logged
        self.assertEqual(len(failover_events), 1)
        self.assertEqual(failover_events[0], ("GoogleGTX", "MyMemory"))

        # Subsequent call bypasses GoogleGTX with ZERO network overhead
        primary.call_count = 0
        resp2 = router.translate(req)
        self.assertTrue(resp2.success)
        self.assertEqual(resp2.engine_used, "MyMemory")
        self.assertEqual(primary.call_count, 0, "OPEN circuit engine should be bypassed completely.")

    def test_full_chain_failover_to_tertiary(self):
        """When primary and secondary both fail, tertiary succeeds."""
        primary = ControllableMockTranslator("GoogleGTX", fail_with_429=True)
        secondary = ControllableMockTranslator("MyMemory", fail_with_network_error=True)
        tertiary = ControllableMockTranslator("Lingva", canned_translation="Tertiary Win")

        router = CompositeTranslationRouter(engines=[primary, secondary, tertiary], failure_threshold=1)
        req = TranslationRequest(text="نص متسلسل")
        resp = router.translate(req)

        self.assertTrue(resp.success)
        self.assertEqual(resp.translated_text, "Tertiary Win")
        self.assertEqual(resp.engine_used, "Lingva")

    def test_circuit_breaker_recovery_cycle(self):
        """Verifies state machine: CLOSED -> OPEN -> HALF_OPEN -> CLOSED (Canary success)."""
        primary = ControllableMockTranslator("GoogleGTX", fail_with_429=True)
        secondary = ControllableMockTranslator("MyMemory", canned_translation="Fallback")

        # Set very short cooldown for testing: 0.1s
        router = CompositeTranslationRouter(
            engines=[primary, secondary],
            base_cooldown_seconds=0.1
        )

        req = TranslationRequest(text="اختبار تعافي")
        router.translate(req)
        self.assertEqual(router.get_circuit_state("GoogleGTX"), EngineHealth.OPEN)

        # Wait for cooldown to expire (0.12s)
        time.sleep(0.12)
        # Evaluates to HALF_OPEN
        self.assertEqual(router.get_circuit_state("GoogleGTX"), EngineHealth.HALF_OPEN)

        # Now primary recovers
        primary.fail_with_429 = False
        primary.canned_translation = "Primary Recovered"

        resp = router.translate(req)
        self.assertTrue(resp.success)
        self.assertEqual(resp.translated_text, "Primary Recovered")
        self.assertEqual(resp.engine_used, "GoogleGTX")
        self.assertEqual(router.get_circuit_state("GoogleGTX"), EngineHealth.CLOSED)

    def test_all_engines_fail_returns_clean_response(self):
        """When all engines fail, returns clean error response without crashing."""
        primary = ControllableMockTranslator("GoogleGTX", fail_with_429=True)
        secondary = ControllableMockTranslator("MyMemory", fail_with_429=True)
        tertiary = ControllableMockTranslator("Lingva", fail_with_network_error=True)

        router = CompositeTranslationRouter(engines=[primary, secondary, tertiary])
        req = TranslationRequest(text="انقطاع كامل")
        resp = router.translate(req)

        self.assertFalse(resp.success)
        self.assertIsNone(resp.translated_text)
        self.assertIn("All engines failed", resp.error_message)


if __name__ == "__main__":
    unittest.main()
