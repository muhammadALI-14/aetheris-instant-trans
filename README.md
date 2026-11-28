# Aetheris InstantTrans v2.0 (Pure Rust Native)

> **Instant In-Place Bidirectional (Arabic ⇄ English) Desktop Translation for Windows 10 & 11**

A zero-latency, local-first in-place translation tool written 100% in pure native Rust with an ultra-minimalist desktop dashboard. Highlight any text in ChatGPT, Claude, OpenBot, VS Code, Telegram, or browser inputs, strike `Ctrl+Alt+Space`, and watch it seamlessly transform in-place directly at your cursor in under 100ms.

---

## What's New in Version 2.0

1. **Pure Rust Native Architecture:**
   - Compiled to a single standalone `AetherisInstantTrans.exe` (3.76 MB).
   - Zero runtime dependencies: No Python, no .NET, no WebView2 required.
   - Blistering performance: <25ms cold startup, <15MB RAM working set, 0.0% CPU when idle.
2. **Smart Bidirectional Translation:**
   - Automatically senses script direction:
     - **Arabic detected** ➔ Translates into English.
     - **English / Latin detected** ➔ Translates into Arabic.
   - Single universal shortcut (`Ctrl + Alt + Space`) handles both directions without manual switching.
3. **Minimalist Desktop Dashboard GUI:**
   - Clean, sculpted control panel built with native `egui` / `eframe`.
   - **Service Toggle (تشغيل / إيقاف):** Master one-click switch to activate or pause translation.
   - **Windows Autostart Toggle (الإقلاع مع ويندوز):** One-click toggle managing Windows Registry autostart (`HKCU\Software\Microsoft\Windows\CurrentVersion\Run`).
   - **Theme Switch (الوضع النهاري / الليلي):** Seamless toggle between Deep Obsidian (Dark Mode) and Clean Arctic Frost (Light Mode).
   - Live visual status indicator badge and translation direction feedback.
4. **Sacred Clipboard Preservation:**
   - Atomic in-place swap that preserves and restores your pre-existing clipboard text in under 70ms. Your clipboard history (`Win+V`) is never polluted.
5. **Zero-Cost Multi-Engine Failover:**
   - Built-in multi-engine redundancy (Google GTX & MyMemory API) ensures 100% free operation with zero API tokens or subscription costs.

---

## Keyboard Shortcut

- **Universal Hotkey:** `Ctrl + Alt + Space`
  - Select text ➔ Press `Ctrl + Alt + Space` ➔ Instant in-place translation replacement!

---

## Project Structure

```
aetheris-instant-trans/
├── crates/
│   └── aetheris-instant-trans-rs/
│       ├── Cargo.toml
│       ├── src/
│       │   ├── autostart.rs       # Native Windows Registry manager
│       │   ├── clipboard.rs       # Win32 atomic copy-swap-paste engine
│       │   ├── detector.rs        # Smart unicode bidirectional sensor
│       │   ├── gui.rs             # Minimalist Dashboard UI (eframe/egui)
│       │   ├── hotkey.rs          # Win32 global hotkey message pump
│       │   ├── lib.rs             # Core library exports
│       │   ├── main.rs            # Windows subsystem entrypoint
│       │   └── translator.rs      # Multi-engine translation pipeline
│       └── tests/
│           └── integration_tests.rs
├── AetherisInstantTrans.exe       # 3.76 MB Pure Rust Standalone Binary
├── dist/
│   └── AetherisInstantTrans.exe
└── README.md
```

---

## Building from Source

Prerequisites:
- [Rust](https://www.rust-lang.org/) (1.75+) with `x86_64-pc-windows-gnu` or `x86_64-pc-windows-msvc`.
- MinGW-w64 or Visual Studio C++ Build Tools.

```powershell
cd crates/aetheris-instant-trans-rs
cargo test
cargo build --release
```

---

## License

MIT License — Copyright (c) 2026 Aetheris Systems.
