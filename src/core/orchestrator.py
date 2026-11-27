"""Atomic In-Place Swap & Translation Orchestrator

Coordinates the sacred copy -> translate -> paste -> restore cycle.
Enforces sub-300ms execution, zero data leakage, and resilient failure recovery.
Conforms to SYSTEM_BLUEPRINT.md Section 3.
"""

import logging
import threading
import time
from typing import Optional

from src.config import AppConfig, DEFAULT_CONFIG
from src.core.clipboard import SacredClipboardEngine
from src.core.input_simulator import NativeInputSimulator
from src.services.translator import ITranslationClient, GoogleGtxTranslator, TranslationRequest
from src.services.notifier import NativeNotifier

logger = logging.getLogger("InstantTrans.Orchestrator")


class TranslationOrchestrator:
    """Coordinates atomic in-place translation and clipboard preservation."""

    def __init__(
        self,
        config: Optional[AppConfig] = None,
        clipboard: Optional[SacredClipboardEngine] = None,
        input_sim: Optional[NativeInputSimulator] = None,
        translator: Optional[ITranslationClient] = None,
        notifier: Optional[NativeNotifier] = None
    ):
        self.config = config or DEFAULT_CONFIG
        self.clipboard = clipboard or SacredClipboardEngine(
            lock_retries=self.config.clipboard_lock_retries,
            retry_delay_ms=self.config.clipboard_lock_retry_delay_ms
        )
        self.input_sim = input_sim or NativeInputSimulator(
            modifier_release_delay_ms=self.config.modifier_release_delay_ms,
            operation_delay_ms=self.config.copy_completion_delay_ms
        )
        self.translator = translator or GoogleGtxTranslator(
            endpoint=self.config.gtx_endpoint,
            user_agent=self.config.user_agent
        )
        self.notifier = notifier or NativeNotifier()

        self._processing_lock = threading.Lock()
        self._is_paused = False

    @property
    def is_paused(self) -> bool:
        return self._is_paused

    def set_paused(self, paused: bool) -> None:
        self._is_paused = paused
        logger.info(f"Orchestrator paused state: {paused}")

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
        snapshot = []

        try:
            # Step 1: Sacred Snapshot of user's clipboard
            snapshot = self.clipboard.capture_snapshot()
            seq_before = self.clipboard.get_sequence_number()
            pre_existing_text = self.clipboard.get_unicode_text()

            # Step 2: Extract selected text via Ctrl+C
            self.input_sim.simulate_copy()

            # Poll for clipboard update within timeout bracket (150ms max)
            poll_start = time.perf_counter()
            poll_timeout = self.config.clipboard_poll_timeout_ms / 1000.0
            poll_interval = self.config.clipboard_poll_interval_ms / 1000.0
            updated = False

            while (time.perf_counter() - poll_start) < poll_timeout:
                seq_now = self.clipboard.get_sequence_number()
                if seq_now != seq_before:
                    updated = True
                    break
                time.sleep(poll_interval)

            selected_text = self.clipboard.get_unicode_text()

            # If no sequence update occurred and text is unchanged or empty -> no selection
            if not updated and (selected_text == pre_existing_text or not selected_text):
                logger.debug("No text was selected by user. Aborting swap safely.")
                self.clipboard.restore_snapshot(snapshot)
                return False

            if not selected_text or not selected_text.strip():
                logger.debug("Empty selection extracted. Restoring clipboard.")
                self.clipboard.restore_snapshot(snapshot)
                return False

            # Step 3: Fast Zero-Key Translation Query (<300ms target)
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
            logger.info(f"Swap executed successfully in {total_elapsed:.1f}ms (API latency: {resp.latency_ms:.1f}ms).")
            return True

        except Exception as e:
            logger.error(f"Unexpected error in swap lifecycle: {e}", exc_info=True)
            if snapshot:
                try:
                    self.clipboard.restore_snapshot(snapshot)
                except Exception as restore_err:
                    logger.error(f"Failed to restore clipboard in exception handler: {restore_err}")
            return False

        finally:
            self._processing_lock.release()
