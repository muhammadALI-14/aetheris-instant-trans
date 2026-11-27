# CLIENT_PRD: Aetheris InstantTrans (P-003)
## Instant In-Place Arabic-to-English Desktop Translation for Windows 10/11

**Document ID:** PRD-P003-V1.0  
**Status:** APPROVED (Gate 0 - Scope Freeze)  
**Author:** Steve Jobs (Head of Product & Spec Gatekeeper, Aetheris)  
**Co-Approver:** Vitruvius (Chief System Architect, Aetheris)  
**Target Platform:** Windows 10 (Build 19041+) / Windows 11  
**Distribution:** Portable Windows Standalone Application  

---

## 1. Executive Summary & Problem Statement

### The Problem
AI models and autonomous agents deliver vastly superior results (~99% higher quality, lower token consumption, and tighter instruction following) when prompted in English. However, Arabic-speaking power users and founders must constantly break their cognitive flow by switching windows, opening web translators (Google Translate / DeepL), copying text back and forth, and pasting. This friction destroys velocity.

### The Product Vision
**Zero-friction in-place translation.**  
Select Arabic text anywhere on Windows—inside ChatGPT, Claude, OpenBot, browser inputs, or code editors—press one global keystroke, and within sub-300ms, the Arabic text magically transforms into natural, fluent English directly in-place. The user's clipboard history remains 100% sacred and untainted.

---

## 2. Target User Persona
- **Persona:** Arabic-speaking AI power users, developers, founders, and prompt engineers.
- **Environment:** Windows 10 / 11 desktop and laptop machines.
- **Core Need:** Seamless, instantaneous, distraction-free prompt writing without window switching or subscription overhead.

---

## 3. The Core Magic: 3 Killer Workflows

### Workflow 1: The Instant In-Place Swap (Core Magic)
1. User types an Arabic prompt or thought directly inside any active chatbox or text field (e.g. ChatGPT, Claude, OpenBot, VS Code, Discord, Slack, Browser).
2. User highlights/selects the Arabic text.
3. User triggers global hotkey: **`Ctrl+Alt+Space`** (Primary) or **`Ctrl+Shift+T`** (Configurable Secondary).
4. Within **<300ms**, the selected Arabic text is atomically replaced with accurate, idiomatic English. Focus stays in the input caret. Zero manual paste required.

### Workflow 2: Sacred Clipboard Preservation
1. User already has crucial text, links, or image data in their Windows clipboard / clipboard history (`Win+V`).
2. InstantTrans intercepts the hotkey and executes an internal atomic copy-translate-paste cycle.
3. Immediately upon paste completion (<50ms), InstantTrans restores the user’s previous clipboard payload.
4. Subsequent `Ctrl+V` or `Win+V` inspections prove that the user's prior clipboard content was never destroyed or polluted.

### Workflow 3: Resilient Failure Recovery & System Tray Control
1. **Network Disconnect or Service Timeout:** If the device is offline or the translation endpoint fails to respond within 1500ms, InstantTrans aborts the paste operation.
2. The user's original Arabic text is preserved intact in the input box.
3. A discreet, non-intrusive Windows system notification informs the user: *"Translation unavailable — text preserved"*. No modal dialogs, no screen lock.
4. **System Tray Integration:** A quiet icon in the Windows taskbar system tray allows one-click status toggle (Active / Paused), hotkey reassignment, and clean exit.

---

## 4. Explicit Non-Goals (Scope Ruthlessly Cut)

To maintain extreme speed (<300ms) and minimal resource footprint, the following are strictly **OUT OF SCOPE** for MVP:

1. **NO Electron or Heavy Runtimes:** No multi-hundred-megabyte webview bundles. The application must run as a lightweight native Windows portable binary (<25MB RAM consumption).
2. **NO Cloud Subscriptions or User API Keys:** Zero billing setup, zero credit card requirement, zero configuration hassle. Operates entirely out-of-the-box.
3. **NO OCR or Screen Snapping:** Strictly operates on selectable input text. No bloated computer vision or image capture pipelines.
4. **NO Bloated Settings GUI:** No multi-tab control panels. Configuration resides in a minimal JSON config file alongside the system tray menu.
5. **NO Bidirectional 100-Language Matrix:** The MVP is laser-focused on the single high-impact wedge: **Arabic → English**.
6. **NO Telemetry or Text Logging:** Strict zero-retention privacy. Translated text exists purely in volatile RAM during the translation cycle and is never persisted to disk or sent to analytics.

---

## 5. Technical & Operational Boundaries

| Attribute | Threshold / Target |
| :--- | :--- |
| **End-to-End Latency** | **P50 < 300ms**, **P95 < 500ms** (Broadband connection) |
| **Idle RAM Footprint** | **< 20 MB** resident memory |
| **Active RAM Footprint**| **< 30 MB** peak memory during translation |
| **CPU Usage (Idle)** | **0.0%** (Event-driven keyboard hook) |
| **Binary Size** | **< 15 MB** standalone portable executable |
| **Startup Time** | **< 1.0 second** cold launch to tray |
| **Network Reliance** | Lightweight HTTPS call to zero-key high-speed translation endpoint |

---

## 6. Binary Acceptance Criteria (Hammurabi QA & Al-Kindi Security Gate 3)

Every criterion below is strictly binary (PASS / FAIL). Both QA and Security must sign off 100% PASS before release:

- [ ] **[AC-01] Global Hotkey Hook:** `Ctrl+Alt+Space` and `Ctrl+Shift+T` reliably trigger system-wide across all standard Windows applications (Chrome, Edge, Firefox, VS Code, Windows Terminal, Slack, Discord, Telegram, Notepad).
- [ ] **[AC-02] Atomic In-Place Swap:** When text is selected and the hotkey is pressed, the Arabic text disappears and is replaced by English text at the exact selection bounds without user intervention.
- [ ] **[AC-03] Clipboard Preservation:** Pre-trigger clipboard contents (text, rich formatting, or files) remain identical post-trigger. No spurious translation artifacts remain on the clipboard.
- [ ] **[AC-04] Latency Benchmark:** On a standard broadband connection (>10 Mbps), the round-trip from hotkey release to English text appearance is under 500ms for sentences up to 200 words.
- [ ] **[AC-05] Graceful Offline Recovery:** When network connectivity is disabled or cut, pressing the hotkey leaves the original Arabic selection completely unaltered and delivers a native desktop notification within 1.5 seconds.
- [ ] **[AC-06] Zero-Config / Zero-Key Execution:** Fresh execution on a clean Windows 10/11 sandbox requires no API keys, accounts, or environment variables to function immediately.
- [ ] **[AC-07] System Tray Interface:** System tray icon reflects real-time status (Active = Green / Normal; Paused = Gray / Muted). Right-click menu contains: `Status: Active/Paused`, `Mute Hotkey`, `Exit`.
- [ ] **[AC-08] Memory & Binary Boundary:** Resident process memory does not exceed 30MB during continuous stress testing (100 sequential translations); binary package size is under 15MB.
- [ ] **[AC-09] Privacy & Security Isolation (Al-Kindi Sign-off):** Zero telemetry outbound; zero text payloads written to disk; all clipboard operations use secure OS APIs with immediate buffer clearing.

---

## 7. Sign-off & Architecture Handoff

- **Product Gatekeeper (Steve Jobs):** `SIGNED OFF (Gate 0 Freeze)`
- **System Architecture (Vitruvius):** `APPROVED & CO-SIGNED (Gate 1 - Architecture Approval)`
- **Downstream Receivers:**
  - **Linus Torvalds:** Implementation Lead (Windows API Hook, Fast Endpoint Client, Clipboard Restorer)
  - **Henry Ford:** DevOps & Build Launcher (<30s portable build)
  - **Hammurabi:** Automated & Manual QA Verification against AC-01 to AC-09
  - **Al-Kindi:** Security Audit on Clipboard APIs and Process Permissions
