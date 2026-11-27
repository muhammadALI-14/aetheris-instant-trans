"""Aetheris InstantTrans (P-003) - Global Configuration

Defines hotkey constants, endpoints, timeouts, and execution parameters.
Adheres strictly to SYSTEM_BLUEPRINT.md and V1_1_HARDENING_BLUEPRINT.md.
"""

from dataclasses import dataclass
from typing import Tuple

APP_NAME = "Aetheris InstantTrans"
APP_VERSION = "1.1.0"
AUTHOR = "Aetheris Engineering"

# Win32 Virtual Key & Modifier Codes
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000

VK_SPACE = 0x20
VK_T = 0x54
VK_CONTROL = 0x11
VK_MENU = 0x12  # Alt
VK_SHIFT = 0x10
VK_C = 0x43
VK_V = 0x56

# Standard Clipboard Formats
CF_TEXT = 1
CF_BITMAP = 2
CF_OEMTEXT = 7
CF_DIB = 8
CF_UNICODETEXT = 13
CF_HDROP = 15
CF_LOCALE = 16
CF_DIBV5 = 17

@dataclass(frozen=True)
class HotkeyConfig:
    id: int
    modifiers: int
    vk_code: int
    name: str

@dataclass
class AppConfig:
    # Primary & Secondary Hotkeys
    primary_hotkey: HotkeyConfig = HotkeyConfig(
        id=1,
        modifiers=MOD_CONTROL | MOD_ALT | MOD_NOREPEAT,
        vk_code=VK_SPACE,
        name="Ctrl+Alt+Space"
    )
    secondary_hotkey: HotkeyConfig = HotkeyConfig(
        id=2,
        modifiers=MOD_CONTROL | MOD_SHIFT | MOD_NOREPEAT,
        vk_code=VK_T,
        name="Ctrl+Shift+T"
    )

    # Multi-Engine Translation Service Configuration ($0 Ceiling)
    gtx_endpoint: str = "https://translate.googleapis.com/translate_a/single"
    gtx_fallback_endpoint: str = "https://translate.google.com/translate_a/single"
    mymemory_endpoint: str = "https://api.mymemory.translated.net/get"
    lingva_endpoint: str = "https://lingva.ml/api/v1"
    lingva_mirrors: Tuple[str, ...] = (
        "https://lingva.ml/api/v1",
        "https://translate.plausibility.cloud/api/v1",
        "https://lingva.thedaviddelta.com/api/v1"
    )

    default_source_lang: str = "auto"
    default_target_lang: str = "en"
    user_agent: str = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

    # Circuit Breaker & Rate Limiting (v1.1 Hardening)
    circuit_breaker_cooldown_sec: float = 60.0
    circuit_breaker_max_cooldown_sec: float = 300.0
    circuit_breaker_failure_threshold: int = 2
    backoff_base_ms: int = 500
    backoff_max_ms: int = 16000

    # Multi-Tier Adaptive Latency Polling (ms)
    adaptive_tier1_max_ms: int = 40
    adaptive_tier1_interval_ms: int = 5
    adaptive_tier2_max_ms: int = 150
    adaptive_tier2_interval_ms: int = 10
    adaptive_tier3_max_ms: int = 400
    adaptive_tier3_interval_ms: int = 20
    clipboard_poll_timeout_ms: int = 400
    clipboard_poll_interval_ms: int = 5

    # Clipboard & Lock parameters
    clipboard_lock_retries: int = 5
    clipboard_lock_retry_delay_ms: int = 10
    
    # Input simulation delays (ms)
    modifier_release_delay_ms: int = 30
    copy_completion_delay_ms: int = 30
    paste_completion_delay_ms: int = 120

    # Payload limits & general timeouts
    translation_timeout_ms: int = 1500
    max_get_query_length: int = 1500

    # Notification text
    offline_notification_title: str = "Aetheris InstantTrans"
    offline_notification_message: str = "Translation unavailable — original text preserved."
    fallback_notification_title: str = "InstantTrans Engine Switch"
    fallback_notification_message: str = "Primary engine rate-limited. Switched to fallback engine seamlessly."

DEFAULT_CONFIG = AppConfig()
