# Aetheris InstantTrans v2.1.0 (Pure Rust Native)

> **Instant In-Place Bidirectional (Arabic ⇄ English) Desktop Translation for Windows 10 & 11**

A lightweight, local-first in-place translation tool written 100% in pure native Rust with an ultra-minimalist desktop dashboard. Highlight any text in ChatGPT, Claude, OpenBot, VS Code, Telegram, or browser inputs, strike your customizable shortcut (default `Ctrl+Alt+Space`), and watch it seamlessly transform in-place directly at your cursor.

[![Release](https://img.shields.io/github/v/release/muhammadALI-14/aetheris-instant-trans?style=flat-square)](https://github.com/muhammadALI-14/aetheris-instant-trans/releases/latest)
[![CI](https://github.com/muhammadALI-14/aetheris-instant-trans/actions/workflows/ci.yml/badge.svg)](https://github.com/muhammadALI-14/aetheris-instant-trans/actions)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square)](LICENSE)
[![Platform: Windows](https://img.shields.io/badge/Platform-Windows%2010%20%7C%2011-0078D6?style=flat-square&logo=windows)](https://github.com/muhammadALI-14/aetheris-instant-trans)
[![Language: Rust](https://img.shields.io/badge/Language-Rust%202021-DEA584?style=flat-square&logo=rust)](https://www.rust-lang.org/)

---

## Download

Get the standalone, ready-to-run Windows executable directly from [Releases](https://github.com/muhammadALI-14/aetheris-instant-trans/releases/latest):

- **[AetherisInstantTrans.exe](https://github.com/muhammadALI-14/aetheris-instant-trans/releases/latest/download/AetherisInstantTrans.exe)** (~4.0 MB Standalone Executable)
- **[AetherisInstantTrans-v2.1.0-win64.zip](https://github.com/muhammadALI-14/aetheris-instant-trans/releases/latest/download/AetherisInstantTrans-v2.1.0-win64.zip)** (Portable ZIP)

> **Zero Installation Required:** Download, double-click, and start translating immediately. No Python, .NET runtime, or WebView2 required.

---

## What's New in Version 2.1.0

1. **Customizable Hotkey & Persistent Settings:**
   - Customize your global hotkey directly from the GUI (choose any combination of `Ctrl`, `Alt`, `Shift` + key such as `Space`, `F1-F10`, or letters).
   - "Reset to Default" button restores `Ctrl + Alt + Space` with one click.
   - Settings are automatically persisted in `aetheris_config.json` next to the executable.
2. **Hardened Clipboard Safety & Abort Protection:**
   - Active clipboard change detection using Win32 Sequence Numbers.
   - **Zero Corruption Guarantee:** If `Ctrl+C` fails or no new text is selected, the swap **aborts immediately** without overwriting your text with stale clipboard contents.
   - Guaranteed atomic clipboard restoration in all exit paths.
3. **Smart Ratio Detection & Force Direction Mode:**
   - 30% Arabic character ratio threshold handles mixed sentences naturally (e.g. English text with a stray Arabic word won't trigger an accidental reverse translation).
   - Dedicated "Force Direction" switch in GUI: `Auto`, `Arabic ➔ English`, `English ➔ Arabic`.
4. **Enhanced Visual & Auditory Feedback:**
   - Real-time color-coded status badge: **Green** (Success), **Red** (Error / Hotkey Conflict), **Orange** (Warning / Selection empty), **Blue** (Info).
   - Optional subtle notification chime upon successful swap.
5. **Configurable Delays & Text Safety Guard:**
   - Fine-tune Copy Delay (30ms - 200ms) and Paste Delay (40ms - 250ms) to accommodate heavy IDEs or slower virtual machines.
   - Max character limit guard (default 2000 chars) protects against accidental huge clipboard dumps.
6. **External API Transparency:**
   - Highlighted text is sent encrypted over HTTPS to Google GTX / MyMemory translation endpoints.
   - Zero local tracking, telemetry, or disk logging of user text.

---

## Keyboard Shortcut & Usage

- **Default Hotkey:** `Ctrl + Alt + Space` (customizable in GUI)
- **How to use:**
  1. Highlight any text in any Windows application (browser, chat, text editor, IDE).
  2. Press your hotkey (`Ctrl + Alt + Space`).
  3. The highlighted text is translated and replaced in-place!

---

## Project Structure

```
aetheris-instant-trans/
├── .github/
│   └── workflows/
│       └── ci.yml             # Windows native CI build & deterministic tests
├── src/
│   ├── autostart.rs           # Native Windows Registry manager (HKCU\Run)
│   ├── clipboard.rs           # Win32 atomic copy-swap-paste engine
│   ├── config.rs              # Persistent JSON configuration manager
│   ├── detector.rs            # Smart 30% ratio & force direction sensor
│   ├── gui.rs                 # Minimalist Dashboard UI (eframe/egui)
│   ├── hotkey.rs              # Win32 global hotkey message pump & swap guard
│   ├── lib.rs                 # Core library exports
│   ├── main.rs                # Windows subsystem entrypoint
│   └── translator.rs          # Multi-engine translation pipeline (Google/MyMemory)
├── tests/
│   └── integration_tests.rs   # Deterministic unit & integration tests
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

## Performance & Privacy Notice

- **Response Time:** Typically ~200-400ms end-to-end depending on network latency; `<25ms` local processing.
- **Resource Footprint:** `<15MB` RAM working set, `0.0%` CPU idle.
- **Privacy:** Translation queries are transmitted over encrypted HTTPS to external endpoints (Google GTX / MyMemory) for translation processing. No text is ever stored on disk or sent to any telemetry server.

---

## License

MIT License — Copyright (c) 2026 Aetheris Systems.
