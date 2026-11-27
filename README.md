# Aetheris InstantTrans

> **Instant In-Place Arabic-to-English Desktop Translation for Windows 10 & 11**

A zero-latency, local-first in-place translation tool for Windows. Highlight any Arabic text in ChatGPT, Claude, OpenBot, VS Code, or browser inputs, strike `Ctrl+Alt+Space` or `Ctrl+Shift+T`, and watch it transform into English directly at the cursor in under 300ms.

---

## Key Features

1. **In-Place Atomic Swap:** Replaces highlighted Arabic text in-place at the cursor without switching windows.
2. **Sacred Clipboard Preservation:** Captures a full snapshot of all active clipboard formats (`CF_UNICODETEXT`, `CF_HDROP`, `CF_DIB`, etc.) and restores them within milliseconds post-paste. Your clipboard history (`Win+V`) is never polluted.
3. **Zero Cost & Zero Configuration ($0):** Relies on public Google GTX translation endpoints. No API keys, tokens, or subscription fees required.
4. **Resilient Failure Recovery:** If offline or if the endpoint times out, the swap aborts safely, the original Arabic text remains untouched, and a discreet native Windows notification alerts you.
5. **Ultra-Lightweight:** 0.0% CPU at idle, <20MB RAM, pure native Win32 `ctypes` implementation with zero bloated web runtimes.

---

## Keyboard Shortcuts

- **Primary:** `Ctrl + Alt + Space`
- **Secondary:** `Ctrl + Shift + T`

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
