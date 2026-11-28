// Win32 Global Hotkey & Atomic Swap Orchestrator
// Aetheris InstantTrans v2.0

use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::Arc;
use std::thread::{sleep, spawn};
use std::time::Duration;
use windows_sys::Win32::Foundation::HWND;
use windows_sys::Win32::UI::Input::KeyboardAndMouse::{
    RegisterHotKey, UnregisterHotKey, MOD_ALT, MOD_CONTROL, MOD_NOREPEAT,
};
use windows_sys::Win32::UI::WindowsAndMessaging::{
    DispatchMessageW, GetMessageW, TranslateMessage, MSG, WM_HOTKEY,
};

use crate::clipboard::{read_clipboard_text, simulate_copy, simulate_paste, write_clipboard_text};
use crate::detector::detect_direction;
use crate::translator::Translator;

const HOTKEY_ID: i32 = 0xAE01;
const VK_SPACE: u32 = 0x20;

#[derive(Clone)]
pub struct AppState {
    pub is_running: Arc<AtomicBool>,
    pub status_text: Arc<std::sync::RwLock<String>>,
    pub last_direction: Arc<std::sync::RwLock<String>>,
}

pub fn start_hotkey_listener(state: AppState) {
    spawn(move || {
        let translator = Translator::new();

        unsafe {
            let registered = RegisterHotKey(
                0 as HWND,
                HOTKEY_ID,
                (MOD_CONTROL | MOD_ALT | MOD_NOREPEAT) as u32,
                VK_SPACE,
            );

            if registered == 0 {
                eprintln!("[HOTKEY] Failed to register Ctrl+Alt+Space global hotkey.");
            } else {
                println!("[HOTKEY] Registered Ctrl+Alt+Space successfully.");
            }

            let mut msg: MSG = std::mem::zeroed();
            while GetMessageW(&mut msg, 0 as HWND, 0, 0) > 0 {
                if msg.message == WM_HOTKEY && msg.wParam == HOTKEY_ID as usize {
                    if state.is_running.load(Ordering::SeqCst) {
                        println!("[HOTKEY] Triggered translation swap...");
                        perform_swap(&state, &translator);
                    }
                }
                TranslateMessage(&msg);
                DispatchMessageW(&msg);
            }

            UnregisterHotKey(0 as HWND, HOTKEY_ID);
        }
    });
}

fn perform_swap(state: &AppState, translator: &Translator) {
    // 1. Backup original clipboard
    let original_clip = read_clipboard_text();

    // 2. Trigger copy
    simulate_copy();
    sleep(Duration::from_millis(60));

    // 3. Read copied selection
    let selected_text = match read_clipboard_text() {
        Some(txt) if !txt.trim().is_empty() => txt,
        _ => {
            eprintln!("[HOTKEY] No text selected or clipboard empty.");
            return;
        }
    };

    let direction = detect_direction(&selected_text);
    let sl = direction.source_code();
    let tl = direction.target_code();
    let dir_label = direction.label_ar().to_string();

    {
        if let Ok(mut lock) = state.last_direction.write() {
            *lock = dir_label.clone();
        }
        if let Ok(mut lock) = state.status_text.write() {
            *lock = format!("جاري الترجمة ({}) ...", dir_label);
        }
    }

    // 4. Translate via multi-engine failover
    match translator.translate(&selected_text, sl, tl) {
        Ok(translated) if !translated.trim().is_empty() => {
            // 5. Write translation to clipboard
            write_clipboard_text(&translated);
            sleep(Duration::from_millis(25));

            // 6. Paste in-place
            simulate_paste();
            sleep(Duration::from_millis(70));

            // 7. Restore original clipboard
            if let Some(orig) = original_clip {
                write_clipboard_text(&orig);
            }

            if let Ok(mut lock) = state.status_text.write() {
                *lock = format!("تم الاستبدال بنجاح ({})", dir_label);
            }
        }
        Ok(_) => {
            if let Some(orig) = original_clip {
                write_clipboard_text(&orig);
            }
            if let Ok(mut lock) = state.status_text.write() {
                *lock = "الترجمة فارغة".to_string();
            }
        }
        Err(e) => {
            eprintln!("[HOTKEY] Translation error: {}", e);
            if let Some(orig) = original_clip {
                write_clipboard_text(&orig);
            }
            if let Ok(mut lock) = state.status_text.write() {
                *lock = "خطأ في الترجمة (تحقق من الاتصال)".to_string();
            }
        }
    }
}
