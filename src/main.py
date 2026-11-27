"""Aetheris InstantTrans (P-003) - Main Entrypoint

Coordinates runtime lifecycle: Hotkey Listener, Tray Manager, and Orchestrator.
Runs as a lightweight, zero-cost portable desktop daemon on Windows 10/11.
"""

import logging
import sys
import threading
import time

from src.config import DEFAULT_CONFIG
from src.core.orchestrator import TranslationOrchestrator
from src.hotkey.listener import GlobalHotkeyListener
from src.ui.tray import SystemTrayManager

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] [%(name)s]: %(message)s"
)
logger = logging.getLogger("InstantTrans.Main")


class InstantTransApplication:
    """Top-level application lifecycle controller."""

    def __init__(self):
        self.config = DEFAULT_CONFIG
        self.orchestrator = TranslationOrchestrator(config=self.config)
        self.hotkey_listener = GlobalHotkeyListener(
            callback=self.on_hotkey_triggered,
            hotkeys=[self.config.primary_hotkey, self.config.secondary_hotkey]
        )
        self.tray_manager = SystemTrayManager(
            on_toggle_active=self.on_toggle_active,
            on_exit=self.shutdown,
            initial_active=True
        )
        self._exit_event = threading.Event()

    def on_hotkey_triggered(self) -> None:
        """Invoked asynchronously whenever a registered hotkey is struck."""
        logger.debug("Hotkey event received, executing swap...")
        self.orchestrator.execute_swap()

    def on_toggle_active(self, is_active: bool) -> None:
        """Toggles active/paused state from system tray."""
        self.orchestrator.set_paused(not is_active)
        self.hotkey_listener.set_paused(not is_active)
        logger.info(f"Application state updated: Active={is_active}")

    def run(self) -> None:
        """Starts all components and blocks until shutdown signal."""
        logger.info("Initializing Aetheris InstantTrans (P-003)...")

        # 1. Start Hotkey Listener
        listener_started = self.hotkey_listener.start()
        if not listener_started:
            logger.warning("Hotkey registration timed out or encountered conflicts.")

        # 2. Start System Tray
        self.tray_manager.start()

        logger.info(f"Aetheris InstantTrans is active in system tray. Primary: {self.config.primary_hotkey.name}, Secondary: {self.config.secondary_hotkey.name}")

        # Block main thread until exit event is signaled
        try:
            while not self._exit_event.is_set():
                time.sleep(0.5)
        except (KeyboardInterrupt, SystemExit):
            logger.info("Termination signal received.")
        finally:
            self.shutdown()

    def shutdown(self) -> None:
        """Performs clean and graceful teardown of all subsystem resources."""
        if self._exit_event.is_set():
            return
        logger.info("Shutting down Aetheris InstantTrans...")
        self._exit_event.set()

        try:
            self.hotkey_listener.stop()
        except Exception as e:
            logger.debug(f"Error stopping hotkey listener: {e}")

        try:
            self.tray_manager.stop()
        except Exception as e:
            logger.debug(f"Error stopping tray manager: {e}")

        logger.info("Aetheris InstantTrans stopped successfully.")


def main():
    app = InstantTransApplication()
    app.run()


if __name__ == "__main__":
    main()
