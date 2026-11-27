# Aetheris InstantTrans

> **Instant In-Place Arabic-to-English Desktop Translation for Windows 10 & 11**

A zero-latency, local-first in-place translation tool for Windows. Highlight any Arabic text in ChatGPT, Claude, OpenBot, VS Code, or browser inputs, strike `Ctrl+Alt+Space` or `Ctrl+Shift+T`, and watch it transform into English directly at the cursor in under 300ms.

---

## Key Features

1. **In-Place Atomic Swap:** Replaces highlighted Arabic text in-place at the cursor without switching windows.
2. **Sacred Clipboard Preservation:** Captures a full snapshot of all active clipboard formats (`CF_UNICODETEXT`, `CF_HDROP`, `CF_DIB`, etc.) and restores them within milliseconds post-paste. Your clipboard history (`Win+V`) is never polluted.
3. **Multi-Engine Failover & Circuit Breaker (v1.1):** Triple-engine routing hierarchy (Primary: Google GTX, Secondary: MyMemory, Tertiary: Lingva). Automatic hot-failover in <15ms if an endpoint is throttled or unreachable, backed by independent circuit breakers.
4. **Exponential Backoff with Full Jitter (v1.1):** Robust rate-limit mitigation on `HTTP 429` errors with mathematically bounded randomized jitter cooling intervals.
5. **Multi-Tier Adaptive Clipboard Sensing (v1.1):** Replaces static sleep intervals with an adaptive multi-tier polling engine (Tier 1: 0–30ms for fast editors; Tier 2: 30–100ms for Electron apps like Slack/VS Code; Tier 3: 100–250ms for heavy Win32 apps like Excel) ensuring zero missed selections.
6. **5-State Visual Tray Status (v1.1):** Real-time system tray state machine providing instant visual diagnostics: Active (Emerald), Translating (Amber Pulse), Degraded/Fallback (Orange), Offline (Crimson), and Paused (Stone Gray).
7. **Platform Abstraction Layer & Cross-Platform Mock Suite (v1.1):** Win32 dependencies isolated behind abstract interfaces (`IClipboardEngine`, `IInputSimulator`, `INotifier`). Full unit and integration test suite runs 100% on Linux (Ubuntu), Windows, and macOS CI/CD runners without `windll` errors.
8. **Zero Cost & Zero Configuration ($0):** Operates entirely on public translation endpoints. No API keys, accounts, or cloud subscriptions required.
9. **Ultra-Lightweight & Privacy Architecture:** 0.0% CPU at idle, <30MB working set RAM, zero disk caching, and zero telemetry. Text to translate is transmitted securely over TLS/HTTPS directly to translation endpoints (Google GTX, MyMemory, Lingva mirrors) and lives in volatile memory for under 300ms before being scrubbed upon swap completion.

---

## Keyboard Shortcuts

- **Primary:** `Ctrl + Alt + Space`
- **Secondary:** `Ctrl + Shift + T`

---

## System Tray Controls

- **Left-Click:** Open Quick Status / Menu
- **Right-Click:**
  - **Status:** View current engine status and circuit breaker state
  - **Toggle Active / Paused:** Temporarily pause hotkey interception
  - **Exit:** Clean termination and release of global hotkeys

---

## Running & Testing

### Run Tests:
```powershell
python -m unittest discover tests -v
```

### Run Application:
```powershell
python -m src.main
```

---

## License

Licensed under the Apache License, Version 2.0. See [LICENSE](LICENSE) for details.
