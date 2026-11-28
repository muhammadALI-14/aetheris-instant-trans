// Win32 Native Clipboard & Input Simulation Engine
// Aetheris InstantTrans v2.1.0

use std::thread::sleep;
use std::time::Duration;
use windows_sys::Win32::Foundation::HWND;
use windows_sys::Win32::System::DataExchange::{
    CloseClipboard, EmptyClipboard, GetClipboardData, GetClipboardSequenceNumber,
    OpenClipboard, SetClipboardData,
};
use windows_sys::Win32::System::Memory::{GlobalAlloc, GlobalLock, GlobalUnlock, GHND};
use windows_sys::Win32::UI::Input::KeyboardAndMouse::{
    SendInput, INPUT, INPUT_KEYBOARD, KEYEVENTF_KEYUP, KEYBDINPUT,
    VK_CONTROL, VK_MENU, VK_SHIFT, VK_SPACE,
};

#[link(name = "kernel32")]
extern "system" {
    fn GlobalFree(hMem: *mut std::ffi::c_void) -> *mut std::ffi::c_void;
}

const CF_UNICODETEXT: u32 = 13;
const VK_C: u16 = 0x43;
const VK_V: u16 = 0x56;
const VK_LWIN: u16 = 0x5B;
const VK_RWIN: u16 = 0x5C;

pub fn get_clipboard_sequence() -> u32 {
    unsafe { GetClipboardSequenceNumber() }
}

pub fn read_clipboard_text() -> Option<String> {
    for _ in 0..10 {
        unsafe {
            if OpenClipboard(0 as HWND) != 0 {
                let handle = GetClipboardData(CF_UNICODETEXT);
                if handle != 0 {
                    let ptr = GlobalLock(handle as *mut _) as *const u16;
                    if !ptr.is_null() {
                        let mut len = 0;
                        while *ptr.add(len) != 0 {
                            len += 1;
                        }
                        let slice = std::slice::from_raw_parts(ptr, len);
                        let text = String::from_utf16_lossy(slice);
                        GlobalUnlock(handle as *mut _);
                        CloseClipboard();
                        return Some(text);
                    }
                }
                CloseClipboard();
                return None;
            }
        }
        sleep(Duration::from_millis(15));
    }
    None
}

pub fn write_clipboard_text(text: &str) -> bool {
    let wide: Vec<u16> = text.encode_utf16().chain(std::iter::once(0)).collect();
    let bytes_needed = wide.len() * std::mem::size_of::<u16>();

    for _ in 0..10 {
        unsafe {
            if OpenClipboard(0 as HWND) != 0 {
                EmptyClipboard();
                let h_mem = GlobalAlloc(GHND, bytes_needed);
                if !h_mem.is_null() {
                    let ptr = GlobalLock(h_mem) as *mut u16;
                    if !ptr.is_null() {
                        std::ptr::copy_nonoverlapping(wide.as_ptr(), ptr, wide.len());
                        GlobalUnlock(h_mem);
                        if SetClipboardData(CF_UNICODETEXT, h_mem as isize) != 0 {
                            CloseClipboard();
                            return true;
                        }
                    }
                    GlobalFree(h_mem);
                }
                CloseClipboard();
                return false;
            }
        }
        sleep(Duration::from_millis(15));
    }
    false
}

/// Release any physically held modifiers (Alt, Ctrl, Shift, Space, Win) so SendInput isn't distorted
pub fn release_all_modifiers() {
    unsafe {
        let keys = [VK_MENU, VK_CONTROL, VK_SHIFT, VK_SPACE, VK_LWIN, VK_RWIN];
        let mut inputs: [INPUT; 6] = std::mem::zeroed();
        for (i, &key) in keys.iter().enumerate() {
            inputs[i].r#type = INPUT_KEYBOARD;
            inputs[i].Anonymous.ki = KEYBDINPUT {
                wVk: key,
                wScan: 0,
                dwFlags: KEYEVENTF_KEYUP,
                time: 0,
                dwExtraInfo: 0,
            };
        }
        SendInput(6, inputs.as_mut_ptr(), std::mem::size_of::<INPUT>() as i32);
    }
}

pub fn simulate_copy(delay_ms: u64) {
    release_all_modifiers();
    sleep(Duration::from_millis(delay_ms.max(50)));
    send_ctrl_combo(VK_C);
}

pub fn simulate_paste(delay_ms: u64) {
    release_all_modifiers();
    sleep(Duration::from_millis(delay_ms.max(50)));
    send_ctrl_combo(VK_V);
}

fn send_ctrl_combo(vk_key: u16) {
    unsafe {
        let mut inputs: [INPUT; 4] = std::mem::zeroed();

        // 1. Ctrl Down
        inputs[0].r#type = INPUT_KEYBOARD;
        inputs[0].Anonymous.ki = KEYBDINPUT {
            wVk: VK_CONTROL,
            wScan: 0,
            dwFlags: 0,
            time: 0,
            dwExtraInfo: 0,
        };

        // 2. Key Down
        inputs[1].r#type = INPUT_KEYBOARD;
        inputs[1].Anonymous.ki = KEYBDINPUT {
            wVk: vk_key,
            wScan: 0,
            dwFlags: 0,
            time: 0,
            dwExtraInfo: 0,
        };

        // 3. Key Up
        inputs[2].r#type = INPUT_KEYBOARD;
        inputs[2].Anonymous.ki = KEYBDINPUT {
            wVk: vk_key,
            wScan: 0,
            dwFlags: KEYEVENTF_KEYUP,
            time: 0,
            dwExtraInfo: 0,
        };

        // 4. Ctrl Up
        inputs[3].r#type = INPUT_KEYBOARD;
        inputs[3].Anonymous.ki = KEYBDINPUT {
            wVk: VK_CONTROL,
            wScan: 0,
            dwFlags: KEYEVENTF_KEYUP,
            time: 0,
            dwExtraInfo: 0,
        };

        SendInput(4, inputs.as_mut_ptr(), std::mem::size_of::<INPUT>() as i32);
    }
}
