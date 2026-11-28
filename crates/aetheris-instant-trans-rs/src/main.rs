// Aetheris InstantTrans v2.0 - Main Entrypoint
// Pure Native Rust Desktop Application

#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod autostart;
mod clipboard;
mod detector;
mod gui;
mod hotkey;
mod translator;

use std::sync::atomic::AtomicBool;
use std::sync::{Arc, RwLock};
use eframe::egui::Vec2;
use gui::DashboardApp;
use hotkey::{start_hotkey_listener, AppState};

fn main() -> Result<(), eframe::Error> {
    let state = AppState {
        is_running: Arc::new(AtomicBool::new(true)),
        status_text: Arc::new(RwLock::new("جاهز للترجمة الفورية".to_string())),
        last_direction: Arc::new(RwLock::new("عربي ⇄ إنجليزي".to_string())),
    };

    // Launch background Win32 global hotkey message pump
    start_hotkey_listener(state.clone());

    let options = eframe::NativeOptions {
        viewport: eframe::egui::ViewportBuilder::default()
            .with_inner_size(Vec2::new(340.0, 440.0))
            .with_resizable(false)
            .with_visible(true)
            .with_active(true)
            .with_title("Aetheris InstantTrans v2.0"),
        ..Default::default()
    };

    eframe::run_native(
        "Aetheris InstantTrans v2.0",
        options,
        Box::new(|_cc| Box::new(DashboardApp::new(state))),
    )
}
