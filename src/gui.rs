// Minimalist Dashboard GUI (egui / eframe)
// Aetheris InstantTrans v2.0

use std::sync::atomic::Ordering;
use eframe::egui::{self, Color32, FontId, RichText, Vec2};

use crate::autostart::{is_autostart_enabled, set_autostart};
use crate::hotkey::AppState;

/// Helper to reshape and visually reorder Arabic text for egui rendering
pub fn ar(text: &str) -> String {
    if autonomo_arabic_reshaper::contains_arabic_letters(text) {
        autonomo_arabic_reshaper::reshape_arabic(text)
    } else {
        text.to_string()
    }
}

pub struct DashboardApp {
    state: AppState,
    is_autostart: bool,
    is_dark_mode: bool,
    status_msg: String,
}

impl DashboardApp {
    pub fn new(state: AppState) -> Self {
        let is_autostart = is_autostart_enabled();
        Self {
            state,
            is_autostart,
            is_dark_mode: true,
            status_msg: "جاهز للترجمة الفورية".to_string(),
        }
    }
}

impl eframe::App for DashboardApp {
    fn update(&mut self, ctx: &egui::Context, _frame: &mut eframe::Frame) {
        // Theme control
        if self.is_dark_mode {
            ctx.set_visuals(egui::Visuals::dark());
        } else {
            ctx.set_visuals(egui::Visuals::light());
        }

        // Pull status from background worker
        if let Ok(lock) = self.state.status_text.read() {
            if !lock.is_empty() {
                self.status_msg = lock.clone();
            }
        }

        let is_running = self.state.is_running.load(Ordering::SeqCst);

        egui::CentralPanel::default().show(ctx, |ui| {
            ui.add_space(8.0);

            // 1. Header
            ui.vertical_centered(|ui| {
                ui.label(
                    RichText::new("Aetheris InstantTrans")
                        .font(FontId::proportional(20.0))
                        .strong(),
                );
                ui.label(
                    RichText::new(ar("v2.0 — الترجمة الفورية الذكية"))
                        .font(FontId::proportional(12.0))
                        .color(if self.is_dark_mode {
                            Color32::from_rgb(148, 163, 184)
                        } else {
                            Color32::from_rgb(100, 116, 139)
                        }),
                );
            });

            ui.add_space(10.0);
            ui.separator();
            ui.add_space(10.0);

            // 2. Status Badge & Feature Banner
            ui.vertical_centered(|ui| {
                if is_running {
                    ui.label(
                        RichText::new(ar("● الخدمة نشطة — جاهز للاستبدال"))
                            .font(FontId::proportional(14.0))
                            .color(Color32::from_rgb(16, 185, 129))
                            .strong(),
                    );
                } else {
                    ui.label(
                        RichText::new(ar("○ الخدمة متوقفة مؤقتاً"))
                            .font(FontId::proportional(14.0))
                            .color(Color32::from_rgb(239, 68, 68))
                            .strong(),
                    );
                }

                ui.add_space(6.0);
                ui.label(
                    RichText::new(ar("🌐 تحويل ذكي تلقائي: عربي ⇄ إنجليزي"))
                        .font(FontId::proportional(13.0)),
                );
                ui.label(
                    RichText::new(ar("حدد أي نص واضغط: Ctrl + Alt + Space"))
                        .font(FontId::proportional(11.0))
                        .color(Color32::from_rgb(59, 130, 246)),
                );
            });

            ui.add_space(16.0);

            // 3. Three Master Control Buttons
            let button_size = Vec2::new(ui.available_width(), 44.0);

            // Button 1: Start / Stop Service
            let run_btn_text = if is_running {
                ar("⏸  إيقاف الخدمة")
            } else {
                ar("▶  تشغيل الخدمة")
            };

            let run_btn = egui::Button::new(
                RichText::new(run_btn_text)
                    .font(FontId::proportional(15.0))
                    .strong()
                    .color(if is_running {
                        Color32::from_rgb(239, 68, 68)
                    } else {
                        Color32::from_rgb(16, 185, 129)
                    }),
            );

            if ui.add_sized(button_size, run_btn).clicked() {
                let next_state = !is_running;
                self.state.is_running.store(next_state, Ordering::SeqCst);
                self.status_msg = if next_state {
                    "تم تفعيل خدمة الترجمة".to_string()
                } else {
                    "تم إيقاف خدمة الترجمة".to_string()
                };
            }

            ui.add_space(10.0);

            // Button 2: Windows Autostart Toggle
            let autostart_text = if self.is_autostart {
                ar("🚀  الإقلاع مع ويندوز: مفعّل ✓")
            } else {
                ar("🚀  الإقلاع مع ويندوز: معطّل ✗")
            };

            let autostart_btn = egui::Button::new(
                RichText::new(autostart_text)
                    .font(FontId::proportional(14.0))
                    .strong(),
            );

            if ui.add_sized(button_size, autostart_btn).clicked() {
                let target = !self.is_autostart;
                match set_autostart(target) {
                    Ok(_) => {
                        self.is_autostart = target;
                        self.status_msg = if target {
                            "تم تفعيل الإقلاع التلقائي مع ويندوز".to_string()
                        } else {
                            "تم تعطيل الإقلاع التلقائي مع ويندوز".to_string()
                        };
                    }
                    Err(e) => {
                        self.status_msg = format!("فشل تعديل الإقلاع: {}", e);
                    }
                }
            }

            ui.add_space(10.0);

            // Button 3: Theme Mode Toggle
            let theme_text = if self.is_dark_mode {
                ar("🌙  الوضع الحالي: ليلي")
            } else {
                ar("☀️  الوضع الحالي: نهاري")
            };

            let theme_btn = egui::Button::new(
                RichText::new(theme_text)
                    .font(FontId::proportional(14.0)),
            );

            if ui.add_sized(button_size, theme_btn).clicked() {
                self.is_dark_mode = !self.is_dark_mode;
            }

            ui.add_space(16.0);
            ui.separator();
            ui.add_space(8.0);

            // 4. Status Bar & Feedback
            ui.vertical_centered(|ui| {
                ui.label(
                    RichText::new(ar(&self.status_msg))
                        .font(FontId::proportional(12.0))
                        .color(if self.is_dark_mode {
                            Color32::from_rgb(203, 213, 225)
                        } else {
                            Color32::from_rgb(51, 65, 85)
                        }),
                );
                ui.add_space(6.0);
                ui.label(
                    RichText::new("Aetheris Systems © 2026")
                        .font(FontId::proportional(10.0))
                        .color(Color32::from_rgb(148, 163, 184)),
                );
            });
        });
    }
}
