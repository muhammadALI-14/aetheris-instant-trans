// Win32 Global Hotkey & Atomic Swap Orchestrator
// Aetheris InstantTrans v2.1.0

use std::sync::atomic::{AtomicBool, AtomicU32, Ordering};
use std::sync::{Arc, RwLock};
use std::thread::{sleep, spawn};
use std::time::Duration;
use windows_sys::Win32::Foundation::HWND;
use windows_sys::Win32::System::Threading::GetCurrentThreadId;
use windows_sys::Win32::UI::Input::KeyboardAndMouse::{
    RegisterHotKey, UnregisterHotKey,
};
use windows_sys::Win32::UI::WindowsAndMessaging::{
    DispatchMessageW, GetMessageW, PostThreadMessageW,
    TranslateMessage, MSG, WM_HOTKEY, WM_USER,
};

#[link(name = "user32")]
extern "system" {
    fn MessageBeep(uType: u32) -> i32;
}

use crate::clipboard::{
    get_clipboard_sequence, read_clipboard_text, simulate_copy, simulate_paste,
    write_clipboard_text,
};
use crate::config::AppConfig;
use crate::detector::detect_direction_with_mode;
use crate::translator::Translator;

pub const HOTKEY_ID: i32 = 0xAE01;
pub const WM_RELOAD_HOTKEY: u32 = WM_USER + 101;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum StatusColor {
    Neutral,
    Info,
    Success,
    Warning,
    Error,
}

#[derive(Clone)]
pub struct AppState {
    pub is_running: Arc<AtomicBool>,
    pub status_text: Arc<RwLock<String>>,
    pub status_color: Arc<RwLock<StatusColor>>,
    pub last_direction: Arc<RwLock<String>>,
    pub config: Arc<RwLock<AppConfig>>,
    pub hotkey_registered: Arc<AtomicBool>,
    pub hotkey_error: Arc<RwLock<Option<String>>>,
    pub thread_id: Arc<AtomicU32>,
}

impl AppState {
    pub fn new(config: AppConfig) -> Self {
        Self {
            is_running: Arc::new(AtomicBool::new(true)),
            status_text: Arc::new(RwLock::new("جاهز للترجمة الفورية".to_string())),
            status_color: Arc::new(RwLock::new(StatusColor::Neutral)),
            last_direction: Arc::new(RwLock::new("عربي ⇄ إنجليزي".to_string())),
            config: Arc::new(RwLock::new(config)),
            hotkey_registered: Arc::new(AtomicBool::new(false)),
            hotkey_error: Arc::new(RwLock::new(None)),
            thread_id: Arc::new(AtomicU32::new(0)),
        }
    }

    pub fn set_status(&self, text: &str, color: StatusColor) {
        if let Ok(mut lock) = self.status_text.write() {
            *lock = text.to_string();
        }
        if let Ok(mut lock) = self.status_color.write() {
            *lock = color;
        }
    }

    pub fn request_hotkey_reload(&self) {
        let tid = self.thread_id.load(Ordering::SeqCst);
        if tid != 0 {
            unsafe {
                PostThreadMessageW(tid, WM_RELOAD_HOTKEY, 0, 0);
            }
        }
    }
}

pub fn start_hotkey_listener(state: AppState) {
    spawn(move || {
        let translator = Translator::new();

        unsafe {
            let tid = GetCurrentThreadId();
            state.thread_id.store(tid, Ordering::SeqCst);

            // Initial Hotkey Registration
            register_current_hotkey(&state);

            let mut msg: MSG = std::mem::zeroed();
            while GetMessageW(&mut msg, 0 as HWND, 0, 0) > 0 {
                if msg.message == WM_HOTKEY && msg.wParam == HOTKEY_ID as usize {
                    if state.is_running.load(Ordering::SeqCst) {
                        let cfg = if let Ok(lock) = state.config.read() {
                            lock.clone()
                        } else {
                            AppConfig::default()
                        };
                        perform_swap(&state, &translator, &cfg);
                    }
                } else if msg.message == WM_RELOAD_HOTKEY {
                    register_current_hotkey(&state);
                }
                TranslateMessage(&msg);
                DispatchMessageW(&msg);
            }

            UnregisterHotKey(0 as HWND, HOTKEY_ID);
        }
    });
}

unsafe fn register_current_hotkey(state: &AppState) {
    UnregisterHotKey(0 as HWND, HOTKEY_ID);

    let (mods, vk) = if let Ok(cfg) = state.config.read() {
        (cfg.win32_modifiers(), cfg.hotkey_key_code)
    } else {
        (0x4000 | 0x0001 | 0x0002, 0x20)
    };

    let registered = RegisterHotKey(0 as HWND, HOTKEY_ID, mods, vk);
    if registered == 0 {
        state.hotkey_registered.store(false, Ordering::SeqCst);
        let err_msg = "فشل تسجيل الاختصار (قد يكون مستخدماً في تطبيق آخر)".to_string();
        if let Ok(mut lock) = state.hotkey_error.write() {
            *lock = Some(err_msg.clone());
        }
        state.set_status(&err_msg, StatusColor::Error);
    } else {
        state.hotkey_registered.store(true, Ordering::SeqCst);
        if let Ok(mut lock) = state.hotkey_error.write() {
            *lock = None;
        }
    }
}

fn perform_swap(state: &AppState, translator: &Translator, config: &AppConfig) {
    // 1. Read existing clipboard text as baseline backup
    let original_clip = read_clipboard_text();
    let initial_seq = get_clipboard_sequence();

    // 2. Trigger copy
    simulate_copy();

    // 3. Wait for clipboard to update with NEW copied text
    let mut copied_text: Option<String> = None;
    let poll_interval = Duration::from_millis(15);
    let max_polls = (config.copy_delay_ms / 15).max(4);

    for _ in 0..max_polls {
        sleep(poll_interval);
        let cur_seq = get_clipboard_sequence();
        if cur_seq != initial_seq {
            if let Some(txt) = read_clipboard_text() {
                if !txt.trim().is_empty() && Some(&txt) != original_clip.as_ref() {
                    copied_text = Some(txt);
                    break;
                }
            }
        }
    }

    // Secondary Check: If sequence didn't increment but text changed
    if copied_text.is_none() {
        if let Some(txt) = read_clipboard_text() {
            if !txt.trim().is_empty() && (original_clip.is_none() || Some(&txt) != original_clip.as_ref()) {
                copied_text = Some(txt);
            }
        }
    }

    // 4. CRITICAL VALIDATION: Ensure genuine text was selected and copied
    let selected_text = match copied_text {
        Some(txt) if !txt.trim().is_empty() => txt,
        _ => {
            // Restore original clipboard text immediately! Never overwrite with stale data!
            if let Some(ref orig) = original_clip {
                write_clipboard_text(orig);
            }
            state.set_status("تنبيه: لم يتم تحديد أو نسخ أي نص جديد", StatusColor::Warning);
            return;
        }
    };

    // 5. Enforce Character Length Safety Guard
    if selected_text.chars().count() > config.max_chars {
        if let Some(ref orig) = original_clip {
            write_clipboard_text(orig);
        }
        state.set_status(
            &format!("النص المحدد أطول من الحد الأقصى ({} حرف)", config.max_chars),
            StatusColor::Warning,
        );
        return;
    }

    // 6. Detect Direction according to configured mode
    let direction = detect_direction_with_mode(&selected_text, config.direction_mode);
    let sl = direction.source_code();
    let tl = direction.target_code();
    let dir_label = direction.label_ar().to_string();

    {
        if let Ok(mut lock) = state.last_direction.write() {
            *lock = dir_label.clone();
        }
        state.set_status(&format!("جاري الترجمة ({}) ...", dir_label), StatusColor::Info);
    }

    // 7. Translate via multi-engine failover
    match translator.translate(&selected_text, sl, tl) {
        Ok(translated) if !translated.trim().is_empty() => {
            // Write translation to clipboard
            write_clipboard_text(&translated);
            sleep(Duration::from_millis(25));

            // Paste in-place
            simulate_paste();
            sleep(Duration::from_millis(config.paste_delay_ms));

            // Restore original clipboard
            if let Some(orig) = original_clip {
                write_clipboard_text(&orig);
            }

            // Sound Feedback
            if config.sound_feedback {
                unsafe {
                    MessageBeep(0); // Standard Windows notification sound
                }
            }

            state.set_status(&format!("تم الاستبدال بنجاح ({})", dir_label), StatusColor::Success);
        }
        Ok(_) => {
            if let Some(orig) = original_clip {
                write_clipboard_text(&orig);
            }
            state.set_status("فشل: نتيجة الترجمة فارغة", StatusColor::Error);
        }
        Err(e) => {
            if let Some(orig) = original_clip {
                write_clipboard_text(&orig);
            }
            state.set_status(&format!("خطأ في الترجمة: {}", e), StatusColor::Error);
        }
    }
}
