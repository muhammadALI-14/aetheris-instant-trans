# Aetheris InstantTrans v2.0 (Pure Rust Native)

> **Instant In-Place Bidirectional (Arabic ⇄ English) Desktop Translation for Windows 10 & 11**

A zero-latency, local-first in-place translation tool written 100% in pure native Rust with an ultra-minimalist desktop dashboard. Highlight any text in ChatGPT, Claude, OpenBot, VS Code, Telegram, or browser inputs, strike `Ctrl+Alt+Space`, and watch it seamlessly transform in-place directly at your cursor in under 100ms.

[![Release](https://img.shields.io/github/v/release/muhammadALI-14/aetheris-instant-trans?style=flat-square)](https://github.com/muhammadALI-14/aetheris-instant-trans/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square)](LICENSE)
[![Platform: Windows](https://img.shields.io/badge/Platform-Windows%2010%20%7C%2011-0078D6?style=flat-square&logo=windows)](https://github.com/muhammadALI-14/aetheris-instant-trans)
[![Language: Rust](https://img.shields.io/badge/Language-Rust%202021-DEA584?style=flat-square&logo=rust)](https://www.rust-lang.org/)

---

## Download

Get the standalone, ready-to-run Windows executable directly from [Releases](https://github.com/muhammadALI-14/aetheris-instant-trans/releases/latest):

- **[AetherisInstantTrans.exe](https://github.com/muhammadALI-14/aetheris-instant-trans/releases/latest/download/AetherisInstantTrans.exe)** (~3.79 MB Standalone Executable)
- **[AetherisInstantTrans-v2.0.0-win64.zip](https://github.com/muhammadALI-14/aetheris-instant-trans/releases/latest/download/AetherisInstantTrans-v2.0.0-win64.zip)** (Portable ZIP)

> **Zero Installation Required:** Download, double-click, and start translating immediately. No Python, .NET runtime, or WebView2 required.

---

## Features

1. **Pure Rust Native Architecture:**
   - Single standalone binary (~3.79 MB).
   - Zero runtime dependencies.
   - Ultra-low resource footprint: `<25ms` cold startup, `<15MB` RAM working set, `0.0%` CPU idle.
2. **Smart Bidirectional Translation:**
   - Automatic script detection:
     - **Arabic detected** ➔ Translates into English.
     - **English / Latin detected** ➔ Translates into Arabic.
   - Single universal shortcut (`Ctrl + Alt + Space`) handles both directions without manual switching.
3. **Minimalist Desktop Dashboard GUI:**
   - Clean, native control panel built with `egui` / `eframe` and native Windows typography (`Segoe UI` / `Tahoma`).
   - **Service Toggle (تشغيل / إيقاف):** Master switch to activate or pause translation.
   - **Windows Autostart Toggle (الإقلاع مع ويندوز):** One-click toggle managing Windows Registry autostart (`HKCU\Software\Microsoft\Windows\CurrentVersion\Run`).
   - **Theme Switch (الوضع النهاري / الليلي):** Seamless toggle between Deep Obsidian (Dark Mode) and Clean Arctic Frost (Light Mode).
4. **Sacred Clipboard Preservation:**
   - Atomic in-place swap that preserves and restores your pre-existing clipboard text in under 70ms. Your clipboard history (`Win+V`) is never polluted.
5. **Zero-Cost Multi-Engine Failover:**
   - Built-in multi-engine redundancy (Google GTX & MyMemory API) ensures 100% free operation with zero API tokens or subscription costs.

---

## Usage

1. Launch `AetherisInstantTrans.exe`.
2. Highlight any text in any application (browser, chat, text editor, IDE).
3. Press **`Ctrl + Alt + Space`**.
4. The highlighted text is instantly translated and replaced in-place!

---

## Project Structure

```
aetheris-instant-trans/
├── .github/
│   └── workflows/
│       └── ci.yml             # Windows native CI build & test
├── src/
│   ├── autostart.rs           # Native Windows Registry manager
│   ├── clipboard.rs           # Win32 atomic copy-swap-paste engine
│   ├── detector.rs            # Smart unicode bidirectional sensor
│   ├── gui.rs                 # Minimalist Dashboard UI (eframe/egui)
│   ├── hotkey.rs              # Win32 global hotkey message pump
│   ├── lib.rs                 # Core library exports
│   ├── main.rs                # Windows subsystem entrypoint
│   └── translator.rs          # Multi-engine translation pipeline
├── tests/
│   └── integration_tests.rs   # Comprehensive Win32 & translation tests
├── Cargo.toml
├── Cargo.lock
├── LICENSE
└── README.md
```

---

## Building from Source

Prerequisites:
- [Rust](https://www.rust-lang.org/) (1.75+) with `x86_64-pc-windows-gnu` or `x86_64-pc-windows-msvc`.
- MinGW-w64 or Visual Studio C++ Build Tools.

```powershell
cargo test
cargo build --release
```

The optimized binary will be created at `target/release/AetherisInstantTrans.exe`.

---

## License

MIT License — Copyright (c) 2026 Aetheris Systems.
