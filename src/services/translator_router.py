"""Composite Translation Router with Circuit Breaker & Exponential Jitter Backoff

Enforces resilient Multi-Engine Failover (Google GTX -> MyMemory -> Lingva).
Provides instant hot-failover upon HTTP 429 with zero UI latency.
Conforms to V1_1_HARDENING_BLUEPRINT.md Section 3.1 & Section 3.2.
"""

import logging
import random
import threading
import time
from typing import Callable, Dict, List, Optional

from src.services.translator_base import (
    EngineHealth,
    ITranslationEngine,
    TranslationRequest,
    TranslationResponse,
)

logger = logging.getLogger("InstantTrans.Translator.Router")


def calculate_jitter_backoff(attempt: int, base_ms: int = 500, max_ms: int = 16000) -> float:
    """Calculates backoff delay using Full Jitter formula: random(0, min(max, base * 2^attempt))."""
    temp = min(max_ms, base_ms * (2 ** attempt))
    sleep_ms = random.uniform(temp * 0.5, temp)
    return sleep_ms / 1000.0


class CompositeTranslationRouter(ITranslationEngine):
    """Multi-Engine failover router with independent circuit breakers and rate limit protection."""

    def __init__(
        self,
        engines: List[ITranslationEngine],
        base_cooldown_seconds: float = 60.0,
        max_cooldown_seconds: float = 300.0,
        failure_threshold: int = 2,
        on_failover: Optional[Callable[[str, str], None]] = None
    ):
        if not engines:
            raise ValueError("CompositeTranslationRouter requires at least one translation engine.")
        self.engines = engines
        self.base_cooldown_seconds = base_cooldown_seconds
        self.max_cooldown_seconds = max_cooldown_seconds
        self.failure_threshold = failure_threshold
        self.on_failover = on_failover

        self._lock = threading.Lock()
        self._circuit_states: Dict[str, EngineHealth] = {e.name: EngineHealth.CLOSED for e in engines}
        self._tripped_at: Dict[str, float] = {}
        self._consecutive_trips: Dict[str, int] = {e.name: 0 for e in engines}
        self._consecutive_failures: Dict[str, int] = {e.name: 0 for e in engines}
        self._cooldown_durations: Dict[str, float] = {e.name: base_cooldown_seconds for e in engines}

    @property
    def name(self) -> str:
        return "CompositeRouter"

    def get_circuit_state(self, engine_name: str) -> EngineHealth:
        with self._lock:
            self._evaluate_health_state(engine_name)
            return self._circuit_states.get(engine_name, EngineHealth.CLOSED)

    def set_circuit_state(self, engine_name: str, state: EngineHealth) -> None:
        """Directly sets circuit state for testing and administrative resets."""
        with self._lock:
            self._circuit_states[engine_name] = state
            if state == EngineHealth.OPEN:
                self._tripped_at[engine_name] = time.monotonic()

    def _evaluate_health_state(self, engine_name: str) -> None:
        """Transitions OPEN -> HALF_OPEN if cooldown timer has expired."""
        state = self._circuit_states.get(engine_name, EngineHealth.CLOSED)
        if state == EngineHealth.OPEN:
            tripped_time = self._tripped_at.get(engine_name, 0.0)
            cooldown = self._cooldown_durations.get(engine_name, self.base_cooldown_seconds)
            if (time.monotonic() - tripped_time) >= cooldown:
                logger.info(f"Engine [{engine_name}] cooldown ({cooldown:.1f}s) expired. Probing in HALF_OPEN state.")
                self._circuit_states[engine_name] = EngineHealth.HALF_OPEN

    def _trip_circuit(self, engine_name: str, reason: str, is_rate_limited: bool = False) -> None:
        """Transitions engine circuit to OPEN and computes exponential cooldown."""
        self._circuit_states[engine_name] = EngineHealth.OPEN
        self._tripped_at[engine_name] = time.monotonic()
        self._consecutive_trips[engine_name] += 1
        trips = self._consecutive_trips[engine_name]

        # Exponential backoff on cooldown: base * 2^(trips - 1) up to max_cooldown
        multiplier = 2 ** min(trips - 1, 6)
        cooldown = min(self.max_cooldown_seconds, self.base_cooldown_seconds * multiplier)
        self._cooldown_durations[engine_name] = cooldown

        logger.warning(
            f"Circuit breaker TRIPPED for engine [{engine_name}] -> OPEN. "
            f"Reason: {reason}. Cooldown: {cooldown:.1f}s (Trip #{trips})."
        )

    def _recover_circuit(self, engine_name: str) -> None:
        """Recovers an engine back to CLOSED state."""
        prev_state = self._circuit_states.get(engine_name)
        self._circuit_states[engine_name] = EngineHealth.CLOSED
        self._consecutive_failures[engine_name] = 0
        if prev_state == EngineHealth.HALF_OPEN:
            # Successfully probed canary request, reset trip multiplier
            self._consecutive_trips[engine_name] = 0
            self._cooldown_durations[engine_name] = self.base_cooldown_seconds
            logger.info(f"Canary probe succeeded! Engine [{engine_name}] recovered to CLOSED (Healthy).")

    def translate(self, request: TranslationRequest) -> TranslationResponse:
        """Dispatches translation across prioritized engines with instant hot-failover on failure."""
        start_time = time.perf_counter()
        last_error = None
        attempted_engines: List[str] = []

        for idx, engine in enumerate(self.engines):
            engine_name = engine.name

            with self._lock:
                self._evaluate_health_state(engine_name)
                current_state = self._circuit_states.get(engine_name, EngineHealth.CLOSED)

                if current_state == EngineHealth.OPEN:
                    logger.debug(f"Skipping throttled engine [{engine_name}] (Circuit OPEN).")
                    continue

            # Attempt query on this engine
            attempted_engines.append(engine_name)
            resp = engine.translate(request)

            if resp.success and resp.translated_text:
                with self._lock:
                    self._recover_circuit(engine_name)
                return resp

            # Handle Failure Path
            with self._lock:
                if resp.is_rate_limited:
                    self._trip_circuit(engine_name, resp.error_message or "HTTP 429 Rate Limit", is_rate_limited=True)
                else:
                    self._consecutive_failures[engine_name] += 1
                    if self._consecutive_failures[engine_name] >= self.failure_threshold:
                        self._trip_circuit(
                            engine_name,
                            f"{self.failure_threshold} consecutive failures ({resp.error_message})"
                        )

            last_error = resp.error_message or "Unknown failure"

            # Hot-failover notification if next engine is available
            if idx + 1 < len(self.engines):
                next_engine = self.engines[idx + 1].name
                logger.info(f"Hot failover: [{engine_name}] failed -> Pivoting immediately to [{next_engine}].")
                if self.on_failover:
                    try:
                        self.on_failover(engine_name, next_engine)
                    except Exception as cb_err:
                        logger.debug(f"on_failover callback error: {cb_err}")

        # All engines failed or were throttled
        total_latency = (time.perf_counter() - start_time) * 1000.0
        logger.error(f"All engines exhausted without success. Attempted: {attempted_engines}. Last error: {last_error}")
        return TranslationResponse(
            success=False,
            translated_text=None,
            detected_source=None,
            engine_used="None",
            latency_ms=total_latency,
            error_message=f"All engines failed. Attempted: {attempted_engines}. Error: {last_error}"
        )
