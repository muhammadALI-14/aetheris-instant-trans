// Configuration Management & Persistence Module
// Aetheris InstantTrans v2.1.0

use std::fs;
use std::path::PathBuf;
use serde::{Deserialize, Serialize};

use crate::detector::DirectionMode;

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct AppConfig {
    pub hotkey_ctrl: bool,
    pub hotkey_alt: bool,
    pub hotkey_shift: bool,
    pub hotkey_key_code: u32,
    pub hotkey_key_name: String,
    pub copy_delay_ms: u64,
    pub paste_delay_ms: u64,
    pub max_chars: usize,
    pub direction_mode: DirectionMode,
    pub is_dark_mode: bool,
    pub sound_feedback: bool,
}

impl Default for AppConfig {
    fn default() -> Self {
        Self {
            hotkey_ctrl: true,
            hotkey_alt: true,
            hotkey_shift: false,
            hotkey_key_code: 0x20, // VK_SPACE
            hotkey_key_name: "Space".to_string(),
            copy_delay_ms: 70,
            paste_delay_ms: 80,
            max_chars: 2000,
            direction_mode: DirectionMode::Auto,
            is_dark_mode: true,
            sound_feedback: true,
        }
    }
}

impl AppConfig {
    /// Store configuration inside Admin profile directory as requested by Founder Ali:
    /// C:\Users\Admin\.config\aetheris\aetheris_config.json
    pub fn config_path() -> PathBuf {
        let admin_dir = PathBuf::from(r"C:\Users\Admin\.config\aetheris");
        if let Ok(_) = fs::create_dir_all(&admin_dir) {
            return admin_dir.join("aetheris_config.json");
        }

        if let Ok(userprofile) = std::env::var("USERPROFILE") {
            let p = PathBuf::from(userprofile).join(".config").join("aetheris");
            let _ = fs::create_dir_all(&p);
            return p.join("aetheris_config.json");
        }

        PathBuf::from("aetheris_config.json")
    }

    pub fn load() -> Self {
        let path = Self::config_path();
        if path.exists() {
            if let Ok(content) = fs::read_to_string(&path) {
                if let Ok(cfg) = serde_json::from_str(&content) {
                    return cfg;
                }
            }
        }
        let default_cfg = Self::default();
        let _ = default_cfg.save();
        default_cfg
    }

    pub fn save(&self) -> Result<(), String> {
        let path = Self::config_path();
        if let Some(parent) = path.parent() {
            let _ = fs::create_dir_all(parent);
        }
        let content = serde_json::to_string_pretty(self).map_err(|e| e.to_string())?;
        fs::write(path, content).map_err(|e| e.to_string())
    }

    pub fn hotkey_display(&self) -> String {
        let mut parts = Vec::new();
        if self.hotkey_ctrl {
            parts.push("Ctrl");
        }
        if self.hotkey_alt {
            parts.push("Alt");
        }
        if self.hotkey_shift {
            parts.push("Shift");
        }
        parts.push(&self.hotkey_key_name);
        parts.join(" + ")
    }

    pub fn win32_modifiers(&self) -> u32 {
        let mut mods = 0x4000; // MOD_NOREPEAT
        if self.hotkey_alt {
            mods |= 0x0001; // MOD_ALT
        }
        if self.hotkey_ctrl {
            mods |= 0x0002; // MOD_CONTROL
        }
        if self.hotkey_shift {
            mods |= 0x0004; // MOD_SHIFT
        }
        mods
    }
}
