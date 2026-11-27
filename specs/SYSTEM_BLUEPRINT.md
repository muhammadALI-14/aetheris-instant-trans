# SYSTEM_BLUEPRINT: Aetheris InstantTrans (P-003)
## Architecture Specification & Component Contracts

**Document ID:** ARCH-P003-V1.0  
**Project:** Aetheris InstantTrans (P-003)  
**Status:** APPROVED & CO-SIGNED (Gate 1)  
**Architect:** Vitruvius (Chief System Architect, Aetheris)  
**Co-Approver:** Steve Jobs (Head of Product, Aetheris)  
**Target Platform:** Windows 10 (Build 19041+) / Windows 11  
**Runtime:** Native Portable Executable (Python 3.10+ / PyInstaller / Zero External C-Runtimes)  

---

## 1. Context & Constraints ($0 / Local-First)

### 1.1 Context
Aetheris InstantTrans is a zero-latency, local-first in-place translation agent for Windows. Users writing Arabic prompts inside LLM chatboxes (ChatGPT, Claude, OpenBot, etc.) highlight text, strike a global hotkey, and watch their text transform into idiomatic English directly at the cursor without context switching.

### 1.2 Core Architectural Axioms
1. **Firmitas (Durability):** Non-destructive clipboard lifecycle. Under no circumstance may the user's prior clipboard buffer, file list, or rich text formatting be corrupted, leaked, or lost.
2. **Utilitas (Utility):** Sub-300ms end-to-end execution. Zero background CPU consumption at idle (0.0%). Minimal memory footprint (<25 MB idle, <35 MB peak).
3. **Venustas (Elegance):** Seamless in-place substitution via native Windows OS APIs (`SendInput`, Win32 Clipboard Manager, `RegisterHotKey`). Zero UI bloat, zero cloud registration, zero token bills.
4. **Zero Cost ($0 Rule):** Reliance on public zero-key HTTPS translation endpoints (Google GTX cluster) with graceful offline fallback and zero recurring infrastructure costs.

---

## 2. Component & Boundary Topology

### 2.1 Topology Architecture Diagram

```mermaid
flowchart TD
    subgraph Host["Windows OS User Space"]
        AppWindow["Active Target Input Window\n(ChatGPT / Claude / Browser / Editor)"]
        User["User Interaction\n(Selects Arabic Text)"]
    end

    subgraph CoreDaemon["Aetheris InstantTrans Daemon (Single Process)"]
        Tray["System Tray Manager\n(Shell_NotifyIconW / pystray)\nActive / Paused / Exit"]
        HotkeyHook["Global Hotkey Listener\n(RegisterHotKey / Win32 Msg Pump)\nCtrl+Alt+Space | Ctrl+Shift+T"]
        
        Orchestrator["Translation Orchestrator\n(Execution Pipeline Controller)"]
        
        ClipEngine["Sacred Clipboard Engine\n(Win32 Clipboard API)\nSnapshot -> Isolate -> Restore"]
        InputSim["Native Input Simulator\n(SendInput via ctypes)\nCtrl+C Copy / Ctrl+V Paste"]
        
        TransEngine["Zero-Key Translation Client\n(urllib / httpx / requests)\nGoogle GTX Endpoint (<300ms)"]
        Notifier["Native Toast Notification\n(Windows Notification Service)\nDiscreet Fallback Alert"]
    end

    User -->|Highlights Text| AppWindow
    User -->|Presses Hotkey| HotkeyHook
    HotkeyHook -->|WM_HOTKEY Event| Orchestrator
    
    Orchestrator -->|1. Pause Hotkey / State Check| Tray
    Orchestrator -->|2. Capture Full Snapshot| ClipEngine
    Orchestrator -->|3. Simulate Ctrl+C| InputSim
    InputSim -->|Copy Text| AppWindow
    Orchestrator -->|4. Read Selected Text| ClipEngine
    
    Orchestrator -->|5. Translate ar -> en| TransEngine
    TransEngine -.->|Public HTTPS Call| GoogleGTX["Google GTX Endpoint\n(translate.googleapis.com)"]
    
    alt Success Path (<300ms)
        Orchestrator -->|6. Set Clipboard to Translated Text| ClipEngine
        Orchestrator -->|7. Simulate Ctrl+V| InputSim
        InputSim -->|Replace Text In-Place| AppWindow
        Orchestrator -->|8. Restore Original Snapshot| ClipEngine
    else Failure Path (Timeout / Offline / Empty Selection)
        Orchestrator -->|Abort Swap & Restore Original Clipboard| ClipEngine
        Orchestrator -->|Trigger Toast Notice| Notifier
        Notifier -->|Balloon / Toast Display| User
    end
```

---

## 3. The Sacred Clipboard & In-Place Swap Protocol

The clipboard is shared global state on Windows. To ensure **AC-03 (Clipboard Preservation)**, InstantTrans implements an atomic snapshot and restoration cycle.

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant TargetApp as Active App (Input Caret)
    participant Orchestrator as Orchestrator
    participant WinClip as Win32 Clipboard (Global)
    participant GTX as Google GTX Endpoint

    User->>TargetApp: Highlights Arabic text
    User->>Orchestrator: Strikes Ctrl+Alt+Space
    Note over Orchestrator: Step 1: Sacred Backup
    Orchestrator->>WinClip: OpenClipboard(NULL) & EnumClipboardFormats()
    WinClip-->>Orchestrator: Formats snapshot (CF_UNICODETEXT, CF_HDROP, etc.)
    Orchestrator->>WinClip: CloseClipboard()

    Note over Orchestrator: Step 2: Extract Selected Text
    Orchestrator->>TargetApp: SendInput(Ctrl+C)
    Orchestrator->>WinClip: Poll GetClipboardSequenceNumber() [max 150ms]
    WinClip-->>Orchestrator: Sequence updated -> Read extracted text

    Note over Orchestrator: Step 3: Fast Zero-Key Query
    Orchestrator->>GTX: GET /translate_a/single?client=gtx&sl=auto&tl=en&dt=t&q=...
    alt HTTP 200 OK (<250ms)
        GTX-->>Orchestrator: [["English translated sentence", "نص عربي", ...]]
        Note over Orchestrator: Step 4: Inject Replacement
        Orchestrator->>WinClip: SetClipboardData(CF_UNICODETEXT, translated_text)
        Orchestrator->>TargetApp: SendInput(Ctrl+V)
        Note over TargetApp: Arabic replaced by English in-place!
    else Network Offline / Timeout (>1500ms) / 4xx/5xx
        Note over Orchestrator: Fallback: Abort swap, keep selection
        Orchestrator->>User: Native Toast ("Translation unavailable - text preserved")
    end

    Note over Orchestrator: Step 5: Sacred Restoration
    Orchestrator->>WinClip: OpenClipboard(NULL) -> EmptyClipboard()
    Orchestrator->>WinClip: Re-inject saved formats from Step 1
    Orchestrator->>WinClip: CloseClipboard()
    Note over WinClip: User's original clipboard 100% intact
```

### 3.1 Win32 Clipboard Preservation Algorithm
The preservation routine enumerates and serializes all active clipboard formats:
1. `OpenClipboard(HWND_DESKTOP)`: Acquire lock with 5 retries (10ms exponential backoff).
2. `EnumClipboardFormats(uFormat)`: Loop over all standard formats (`CF_UNICODETEXT`, `CF_TEXT`, `CF_OEMTEXT`, `CF_HDROP`, `CF_DIB`, `CF_HTML`).
3. For each supported format:
   - `hData = GetClipboardData(format)`
   - `pData = GlobalLock(hData)`
   - `dwSize = GlobalSize(hData)`
   - Allocate internal buffer in volatile memory and copy bytes: `memcpy(internal_buf, pData, dwSize)`.
   - `GlobalUnlock(hData)`
4. `CloseClipboard()`.
5. Upon completion or failure of the swap, reopen clipboard, call `EmptyClipboard()`, and restore each format using `GlobalAlloc(GMEM_MOVEABLE, dwSize)` + `SetClipboardData()`.

---

## 4. Exact API & Type Contracts

### 4.1 Global Hotkey Registration
- **Implementation:** Win32 `RegisterHotKey` with dedicated invisible message-only window (`HWND_MESSAGE`).
- **Modifiers:**
  - `MOD_CONTROL (0x0002) | MOD_ALT (0x0001) | MOD_NOREPEAT (0x4000)` with `VK_SPACE (0x0020)`
  - Secondary: `MOD_CONTROL (0x0002) | MOD_SHIFT (0x0004) | MOD_NOREPEAT (0x4000)` with `VK_T (0x0054)`
- **Event Loop:** Standard blocking `GetMessageW(&msg, NULL, 0, 0)` pump running in a dedicated background worker thread. When `msg.message == WM_HOTKEY`, dispatch asynchronously to the Orchestrator thread pool to avoid blocking the OS message queue.

### 4.2 Translation Client Contract

```python
from dataclasses import dataclass
from typing import Optional, List

@dataclass(frozen=True)
class TranslationRequest:
    text: str
    source_lang: str = "auto"
    target_lang: str = "en"
    timeout_ms: int = 1500

@dataclass(frozen=True)
class TranslationResponse:
    success: bool
    translated_text: Optional[str] = None
    detected_source: Optional[str] = None
    latency_ms: float = 0.0
    error_message: Optional[str] = None

class ITranslationClient:
    """Zero-key translation contract."""
    def translate(self, request: TranslationRequest) -> TranslationResponse:
        ...
```

#### Primary Endpoint Specification:
- **URL:** `https://translate.googleapis.com/translate_a/single`
- **Query Params:**
  - `client`: `gtx`
  - `sl`: `auto` (or `ar`)
  - `tl`: `en`
  - `dt`: `t`
  - `ie`: `UTF-8`
  - `oe`: `UTF-8`
  - `q`: URL-encoded source text
- **HTTP Method:** `GET` (Fallback to `POST` with `application/x-www-form-urlencoded` if payload length > 1500 chars).
- **Headers:** `User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36`
- **Response Parsing:** Array schema `[[["Translated text", "Source text", null, null, 10]], ...]`. Concatenate `part[0]` for multi-line inputs.

### 4.3 Windows Input Simulation Contract
Using `SendInput` through `ctypes.windll.user32.SendInput` with `INPUT_KEYBOARD`:
- Releasing modifiers before dispatch to avoid stuck modifier keys.
- Sending `Ctrl+C` down/up sequence.
- Delay bracket: 25ms to allow host application message loop to process clipboard copy.
- Sending `Ctrl+V` down/up sequence.

---

## 5. System Tray & Runtime State Machine

### 5.1 States
- `STATE_ACTIVE`: Hotkey hook enabled; system tray icon displays standard active icon; intercepting shortcuts.
- `STATE_PAUSED`: Hotkey hook unregistered or ignored; icon rendered in monochrome/muted state; keyboard events pass straight to host OS.
- `STATE_PROCESSING`: Transient state (<300ms) while atomic swap is executing. Concurrent hotkey triggers are debounced/dropped.
- `STATE_TERMINATING`: Clean teardown of message pump, hotkey unregistration (`UnregisterHotKey`), tray removal (`Shell_NotifyIconW(NIM_DELETE)`), and process exit.

### 5.2 System Tray Menu (Right-Click)
```text
+------------------------------+
| Aetheris InstantTrans (v1.0) |
+------------------------------+
| [✓] Active                   |
| [ ] Pause Hotkey             |
| ---------------------------- |
| Shortcut: Ctrl+Alt+Space     |
| ---------------------------- |
| Exit                         |
+------------------------------+
```

---

## 6. Failure Modes, Edge Cases & Threat Model

| Failure Mode / Scenario | Root Cause | Architectural Mitigation |
| :--- | :--- | :--- |
| **No Text Selected** | User pressed hotkey with cursor resting inside blank input. | `Ctrl+C` produces no clipboard sequence change within 100ms. Abort cycle immediately. No notification needed, zero cursor flicker. |
| **Network Unavailable / DNS Failure** | Laptop disconnected from Wi-Fi or offline. | Translation client times out after 1200ms. Abort in-place swap. Post native Windows Toast: *"Network offline — original text preserved"*. Restore clipboard. |
| **Endpoint Rate Limiting (HTTP 429)** | Extreme burst of translations (>50 requests/min). | Exponential backoff retry with secondary mirror endpoint (`lingva.ml` or fallback mirror) or graceful toast notification. |
| **Target Field Read-Only** | User triggered hotkey over protected UI / disabled text area. | `Ctrl+V` has no effect on target. Clipboard is restored safely. No crash or hung process. |
| **Clipboard Locked by Another App** | Third-party app (e.g. Office Clipboard, Ditto) holding `OpenClipboard`. | Retry loop with 5 attempts separated by 10ms `Sleep`. If permanently locked, abort and notify user. |
| **Non-Arabic Input** | User highlights English or French text. | `sl=auto` detects non-Arabic; if source matches target (`en`), bypass swap or translate seamlessly without breaking. |
| **Memory Leak / Resident Bloat** | Continuous long-running process in system tray. | Pure stateless execution. No historical text queues stored in memory. GC unbinds all buffers post-cycle. Resident RAM capped under 20MB. |

---

## 7. Project File & Directory Layout

To be handed over to **Linus Torvalds** (Implementation Lead), **Henry Ford** (DevOps), **Hammurabi** (QA), and **Al-Kindi** (Security):

```text
aetheris-instant-trans/
│
├── specs\
│   ├── CLIENT_PRD.md                   # Gate 0 Product Specification (Steve Jobs)
│   └── SYSTEM_BLUEPRINT.md             # Gate 1 Architecture Specification (Vitruvius)
│
├── src\
│   ├── __init__.py
│   ├── main.py                         # Single entrypoint & lifecycle coordinator
│   ├── config.py                       # Configuration defaults (Hotkeys, timeouts)
│   ├── core\
│   │   ├── __init__.py
│   │   ├── orchestrator.py             # Atomic execution coordinator
│   │   ├── clipboard.py                # Win32 Sacred Clipboard backup & restore engine
│   │   └── input_simulator.py          # Native ctypes SendInput keyboard injector
│   │
│   ├── hotkey\
│   │   ├── __init__.py
│   │   └── listener.py                 # Win32 RegisterHotKey & message pump loop
│   │
│   ├── services\
│   │   ├── __init__.py
│   │   ├── translator.py               # Fast zero-key Google GTX translation client
│   │   └── notifier.py                 # Native Windows toast / balloon alerts
│   │
│   └── ui\
│       ├── __init__.py
│       └── tray.py                     # Windows System Tray manager (Active/Pause/Exit)
│
├── tests\
│   ├── test_clipboard.py               # Sacred clipboard integrity & format preservation
│   ├── test_translator.py              # Latency & endpoint parsing verification
│   └── test_orchestrator.py            # Simulated swap & timeout recovery
│
├── assets\
│   ├── icon_active.ico                 # Green active tray icon
│   └── icon_paused.ico                 # Muted paused tray icon
│
├── scripts\
│   ├── build_portable.ps1              # Henry Ford 1-click PyInstaller build script
│   └── run_dev.ps1                     # Rapid development runner
│
├── requirements.txt                    # Minimal dependencies (requests/httpx, pystray, pillow)
└── README.md                           # Quickstart & architectural summary
```

---

## 8. Handoff Contracts & Gate Interfaces

### 8.1 For Linus Torvalds (Implementation Lead):
- Implement clean, modular code strictly conforming to the layout above.
- Zero dependencies on bloated web runtimes. Rely directly on standard library + `ctypes` / `win32` APIs wherever possible.
- Ensure `test_clipboard.py` proves non-destructive restoration before signing off Gate 2.

### 8.2 For Henry Ford (DevOps & Build Infrastructure):
- Deliver a single portable executable `< 15 MB` via PyInstaller (`--onefile --noconsole`).
- Launch speed from execution to system tray must be `< 1.0 second`.
- Provide automated build script `build_portable.ps1`.

### 8.3 For Hammurabi (QA Gatekeeper):
- Verify against all 9 Acceptance Criteria (`AC-01` to `AC-09`).
- Run stress tests with 100 sequential hotkey triggers across Chrome, VS Code, and Slack.

### 8.4 For Al-Kindi (Cybersecurity Gatekeeper):
- Verify zero-retention privacy: no clipboard history written to disk, no external analytics or telemetry endpoints.
- Validate that the translation HTTP request carries no identifying tokens or telemetry.

---

## 9. Architectural Verdict

- **Decision:** **`APPROVED (Gate 1 Architecture Signed Off)`**
- **Co-Sign Status:** Both `CLIENT_PRD.md` and `SYSTEM_BLUEPRINT.md` are locked and synchronized.
- **Next Gate:** CDOS Gate 2 — Implementation Sprint assigned to **Linus Torvalds**.