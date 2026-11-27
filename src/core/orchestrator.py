"""Atomic In-Place Swap & Hardened Translation Orchestrator

Coordinates the sacred copy -> translate -> paste -> restore cycle.
Enforces sub-300ms execution, multi-tier adaptive latency sensing,
circuit breaker failover, and zero-leak clipboard preservation.
Conforms to V1_1_HARDENING_BLUEPRINT.md Section 3.4.
"""

import logging
import threading
import time
from typing import Callable, Optional, Tuple

from src.config import AppConfig, DEFAULT_CONFIG
from src.core.factory import PlatformFactory
from src.core.interfaces import IClipboardEngine, IInputSimulator, INotifier
from src.services.translator_base import ITranslationEngine, TranslationRequest
from src.services.translator_gtx import GoogleGtxEngine
from src.services.translator_mymemory import MyMemoryEngine
from src.services.translator_lingva import LingvaEngine
from src.services.translator_router import CompositeTranslationRouter

logger = logging.getLogger("InstantTrans.Orchestrator")


class TranslationOrchestrator:
    """Coordinates atomic in-place translation with adaptive sensing and multi-engine resilience."""

    def __init__(
        self,
        config: Optional[AppConfig] = None,
        clipboard: Optional[IClipboardEngine] = None,
        input_sim: Optional[IInputSimulator] = None,
        translator: Optional[ITranslationEngine] = None,
        notifier: Optional[INotifier] = None,
        on_status_change: Optional[Callable[[str], None]] = None
    ):
        self.config = config or DEFAULT_CONFIG
        self.clipboard = clipboard or PlatformFactory.get_clipboard_engine(
            lock_retries=self.config.clipboard_lock_retries,
            retry_delay_ms=self.config.clipboard_lock_retry_delay_ms
        )
        self.input_sim = input_sim or PlatformFactory.get_input_simulator(
            clipboard=self.clipboard,
            modifier_release_delay_ms=self.config.modifier_release_delay_ms,
            operation_delay_ms=self.config.copy_completion_delay_ms
        )
        self.notifier = notifier or PlatformFactory.get_notifier()
        self.on_status_change = on_status_change

        # Setup default resilient multi-engine router if translator not specified
        if translator is not None:
            self.translator = translator
        else:
            gtx = GoogleGtxEngine(
                endpoint=self.config.gtx_endpoint,
                fallback_endpoint=self.config.gtx_fallback_endpoint,
                user_agent=self.config.user_agent
            )
            mymem = MyMemoryEngine(
                endpoint=self.config.mymemory_endpoint,
                user_agent=self.config.user_agent
            )
            lingva = LingvaEngine(
                mirrors=self.config.lingva_mirrors,
                user_agent=self.config.user_agent
            )
            self.translator = CompositeTranslationRouter(
                engines=[gtx, mymem, lingva],
                base_cooldown_seconds=self.config.circuit_breaker_cooldown_sec,
                max_cooldown_seconds=self.config.circuit_breaker_max_cooldown_sec,
                failure_threshold=self.config.circuit_breaker_failure_threshold,
                on_failover=self._on_engine_failover
            )

        self._processing_lock = threading.Lock()
        self._is_paused = False
        self._is_degraded = False

    @property
    def is_paused(self) -> bool:
        return self._is_paused

    def set_paused(self, paused: bool) -> None:
        self._is_paused = paused
        status = "PAUSED" if paused else ("DEGRADED" if self._is_degraded else "ACTIVE")
        self._update_status(status)
        logger.info(f"Orchestrator paused state: {paused}")

    def _update_status(self, status: str) -> None:
        if self.on_status_change:
            try:
                self.on_status_change(status)
            except Exception as e:
                logger.debug(f"Error in on_status_change callback: {e}")

    def _on_engine_failover(self, from_engine: str, to_engine: str) -> None:
        """Callback invoked when composite router pivots to fallback engine."""
        self._is_degraded = True
        self._update_status("DEGRADED")
        logger.warning(f"Engine degraded: {from_engine} rate-limited. Pivoted to {to_engine}.")
        self.notifier.notify(
            self.config.fallback_notification_title,
            self.config.fallback_notification_message,
            is_warning=True
        )

    def wait_for_clipboard_update(
        self,
        baseline_seq: int,
        baseline_text: Optional[str],
        max_timeout_ms: int = 400
    ) -> Tuple[bool, Optional[str]]:
        """Multi-Tier Adaptive Polling:

        Tier 1 (0-40ms):   5ms interval (standard editors/browsers)
        Tier 2 (40-150ms): 10ms interval (Electron apps: Slack, Teams)
        Tier 3 (150-400ms): 20ms interval (heavy apps: Excel, legacy Win32)
        """
        start_time = time.perf_counter()
        timeout_sec = max_timeout_ms / 1000.0

        while (time.perf_counter() - start_time) < timeout_sec:
            current_seq = self.clipboard.get_sequence_number()
            if current_seq != baseline_seq:
                current_text = self.clipboard.get_unicode_text()
                if current_text and current_text.strip():
                    return True, current_text

            elapsed_ms = (time.perf_counter() - start_time) * 1000.0
            if elapsed_ms < self.config.adaptive_tier1_max_ms:
                interval_sec = self.config.adaptive_tier1_interval_ms / 1000.0
            elif elapsed_ms < self.config.adaptive_tier2_max_ms:
                interval_sec = self.config.adaptive_tier2_interval_ms / 1000.0
            else:
                interval_sec = self.config.adaptive_tier3_interval_ms / 1000.0

            time.sleep(interval_sec)

        # After timeout: only return True if sequence number incremented or text content mutated
        current_seq = self.clipboard.get_sequence_number()
        current_text = self.clipboard.get_unicode_text()
        if (current_seq != baseline_seq or current_text != baseline_text) and current_text and current_text.strip():
            return True, current_text

        return False, None

    def execute_swap(self) -> bool:
        """Executes the full in-place translation lifecycle."""
        if self._is_paused:
            logger.debug("Swap triggered while paused - ignoring.")
            return False

        # Debounce: avoid concurrent executions
        if not self._processing_lock.acquire(blocking=False):
            logger.debug("Swap already in progress - dropping concurrent trigger.")
            return False

        cycle_start = time.perf_counter()
        snapshot = None

        try:
            self._update_status("TRANSLATING")

            # Step 1: Sacred Snapshot of user's clipboard
            snapshot = self.clipboard.capture_snapshot()
            seq_before = self.clipboard.get_sequence_number()
            pre_existing_text = self.clipboard.get_unicode_text()

            # Step 2: Extract selected text via simulated Ctrl+C
            self.input_sim.simulate_copy()

            # Adaptive Sensing: Poll for clipboard update within multi-tier bracket (up to 250ms)
            updated, selected_text = self.wait_for_clipboard_update(
                baseline_seq=seq_before,
                baseline_text=pre_existing_text,
                max_timeout_ms=self.config.clipboard_poll_timeout_ms
            )

            # If no selection detected -> abort safely and restore clipboard
            if not updated or not selected_text or not selected_text.strip():
                logger.debug("No text was selected by user. Aborting swap safely.")
                self.clipboard.restore_snapshot(snapshot)
                self._update_status("DEGRADED" if self._is_degraded else "ACTIVE")
                return False

            # Step 3: Resilient Multi-Engine Translation Query (<300ms target)
            req = TranslationRequest(
                text=selected_text,
                source_lang=self.config.default_source_lang,
                target_lang=self.config.default_target_lang,
                timeout_ms=self.config.translation_timeout_ms
            )
            resp = self.translator.translate(req)

            # Failure / Offline path: abort swap, preserve text, notify user
            if not resp.success or not resp.translated_text:
                logger.warning(f"Translation failed ({resp.error_message}). Triggering fallback.")
                self.clipboard.restore_snapshot(snapshot)
                self._update_status("OFFLINE")
                self.notifier.notify(
                    self.config.offline_notification_title,
                    self.config.offline_notification_message,
                    is_warning=True
                )
                return False

            # Step 4: Inject Replacement via Ctrl+V
            self.clipboard.set_unicode_text(resp.translated_text)
            self.input_sim.simulate_paste()

            # Brief pause for target app message pump to read clipboard
            time.sleep(self.config.paste_completion_delay_ms / 1000.0)

            # Step 5: Sacred Restoration
            self.clipboard.restore_snapshot(snapshot)

            total_elapsed = (time.perf_counter() - cycle_start) * 1000.0
            logger.info(
                f"Swap executed successfully in {total_elapsed:.1f}ms "
                f"[Engine: {resp.engine_used}, API Latency: {resp.latency_ms:.1f}ms]."
            )
            self._update_status("DEGRADED" if self._is_degraded else "ACTIVE")
            return True

        except Exception as e:
            logger.error(f"Unexpected error in swap lifecycle: {e}", exc_info=True)
            if snapshot is not None:
                try:
                    self.clipboard.restore_snapshot(snapshot)
                except Exception as restore_err:
                    logger.error(f"Failed to restore clipboard in exception handler: {restore_err}")
            self._update_status("OFFLINE")
            return False

        finally:
            self._processing_lock.release()
