// Windows Registry Autostart Manager
// Aetheris InstantTrans v2.1.0

use std::env;
use std::ffi::OsStr;
use std::os::windows::ffi::OsStrExt;
use std::ptr::null_mut;
use windows_sys::Win32::Foundation::ERROR_SUCCESS;
use windows_sys::Win32::System::Registry::{
    HKEY_CURRENT_USER, KEY_READ, KEY_WRITE, REG_SZ,
    RegCloseKey, RegDeleteValueW, RegOpenKeyExW, RegQueryValueExW, RegSetValueExW,
};

const RUN_SUBKEY: &str = "Software\\Microsoft\\Windows\\CurrentVersion\\Run\0";
const APP_NAME: &str = "AetherisInstantTrans\0";
const ERROR_FILE_NOT_FOUND: u32 = 2;

fn to_wide_chars(s: &str) -> Vec<u16> {
    OsStr::new(s).encode_wide().chain(std::iter::once(0)).collect()
}

pub fn is_autostart_enabled() -> bool {
    unsafe {
        let subkey = to_wide_chars(RUN_SUBKEY);
        let mut hkey = 0;
        if RegOpenKeyExW(HKEY_CURRENT_USER, subkey.as_ptr(), 0, KEY_READ, &mut hkey) != ERROR_SUCCESS {
            return false;
        }

        let app_name = to_wide_chars(APP_NAME);
        let mut data_type = 0;
        let mut data_size = 0;
        let res = RegQueryValueExW(
            hkey,
            app_name.as_ptr(),
            null_mut(),
            &mut data_type,
            null_mut(),
            &mut data_size,
        );

        RegCloseKey(hkey);
        res == ERROR_SUCCESS && data_size > 0
    }
}

pub fn set_autostart(enable: bool) -> Result<(), String> {
    unsafe {
        let subkey = to_wide_chars(RUN_SUBKEY);
        let mut hkey = 0;
        let res = RegOpenKeyExW(HKEY_CURRENT_USER, subkey.as_ptr(), 0, KEY_WRITE, &mut hkey);
        if res != ERROR_SUCCESS {
            return Err(format!("Failed to open registry run key: error code {}", res));
        }

        let app_name = to_wide_chars(APP_NAME);

        let op_res = if enable {
            let current_exe = env::current_exe().map_err(|e| e.to_string())?;
            let formatted_path = format!("\"{}\"", current_exe.display());
            let wide_val = to_wide_chars(&formatted_path);
            let byte_len = (wide_val.len() * 2) as u32;

            RegSetValueExW(
                hkey,
                app_name.as_ptr(),
                0,
                REG_SZ,
                wide_val.as_ptr() as *const u8,
                byte_len,
            )
        } else {
            RegDeleteValueW(hkey, app_name.as_ptr())
        };

        RegCloseKey(hkey);

        // Treat ERROR_SUCCESS or ERROR_FILE_NOT_FOUND (value already absent) as successful
        if op_res == ERROR_SUCCESS || (!enable && op_res == ERROR_FILE_NOT_FOUND) {
            Ok(())
        } else {
            Err(format!("Registry operation failed with code: {}", op_res))
        }
    }
}
