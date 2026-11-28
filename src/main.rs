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
        Box::new(|cc| {
            let mut fonts = eframe::egui::FontDefinitions::default();

            // Load Windows fonts that have complete Arabic glyphs and presentation forms
            let font_paths = [
                ("arial", r"C:\Windows\Fonts\arial.ttf"),
                ("tahoma", r"C:\Windows\Fonts\tahoma.ttf"),
                ("segoeui", r"C:\Windows\Fonts\segoeui.ttf"),
            ];

            for (name, path) in &font_paths {
                if let Ok(bytes) = std::fs::read(path) {
                    fonts.font_data.insert(
                        name.to_string(),
                        eframe::egui::FontData::from_owned(bytes),
                    );
                    fonts
                        .families
                        .entry(eframe::egui::FontFamily::Proportional)
                        .or_default()
                        .insert(0, name.to_string());
                    fonts
                        .families
                        .entry(eframe::egui::FontFamily::Monospace)
                        .or_default()
                        .push(name.to_string());
                }
            }

            cc.egui_ctx.set_fonts(fonts);

            Box::new(DashboardApp::new(state))
        }),
    )
}
