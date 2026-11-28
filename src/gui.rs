// Minimalist Dashboard GUI (egui / eframe)
// Aetheris InstantTrans v2.1.0

use std::sync::atomic::Ordering;
use eframe::egui::{self, Color32, FontId, RichText, Vec2};

use crate::autostart::{is_autostart_enabled, set_autostart};
use crate::detector::DirectionMode;
use crate::hotkey::{AppState, StatusColor};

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
    show_advanced: bool,
    edit_ctrl: bool,
    edit_alt: bool,
    edit_shift: bool,
    edit_key_name: String,
    edit_key_code: u32,
}

impl DashboardApp {
    pub fn new(state: AppState) -> Self {
        let is_autostart = is_autostart_enabled();
        let (ctrl, alt, shift, key_name, key_code) = if let Ok(cfg) = state.config.read() {
            (
                cfg.hotkey_ctrl,
                cfg.hotkey_alt,
                cfg.hotkey_shift,
                cfg.hotkey_key_name.clone(),
                cfg.hotkey_key_code,
            )
        } else {
            (true, true, false, "Space".to_string(), 0x20)
        };

        Self {
            state,
            is_autostart,
            show_advanced: false,
            edit_ctrl: ctrl,
            edit_alt: alt,
            edit_shift: shift,
            edit_key_name: key_name,
            edit_key_code: key_code,
        }
    }
}

impl eframe::App for DashboardApp {
    fn update(&mut self, ctx: &egui::Context, _frame: &mut eframe::Frame) {
        let is_dark = if let Ok(cfg) = self.state.config.read() {
            cfg.is_dark_mode
        } else {
            true
        };

        if is_dark {
            ctx.set_visuals(egui::Visuals::dark());
        } else {
            ctx.set_visuals(egui::Visuals::light());
        }

        let is_running = self.state.is_running.load(Ordering::SeqCst);
        let status_msg = if let Ok(lock) = self.state.status_text.read() {
            lock.clone()
        } else {
            "جاهز للترجمة الفورية".to_string()
        };

        let status_color = if let Ok(lock) = self.state.status_color.read() {
            *lock
        } else {
            StatusColor::Neutral
        };

        let hotkey_disp = if let Ok(cfg) = self.state.config.read() {
            cfg.hotkey_display()
        } else {
            "Ctrl + Alt + Space".to_string()
        };

        let cur_mode = if let Ok(cfg) = self.state.config.read() {
            cfg.direction_mode
        } else {
            DirectionMode::Auto
        };

        egui::CentralPanel::default().show(ctx, |ui| {
            egui::ScrollArea::vertical().show(ui, |ui| {
                ui.add_space(6.0);

                // 1. Header
                ui.vertical_centered(|ui| {
                    ui.label(
                        RichText::new("Aetheris InstantTrans")
                            .font(FontId::proportional(20.0))
                            .strong(),
                    );
                    ui.label(
                        RichText::new(ar("v2.1.0 — الترجمة الفورية الذكية"))
                            .font(FontId::proportional(12.0))
                            .color(if is_dark {
                                Color32::from_rgb(148, 163, 184)
                            } else {
                                Color32::from_rgb(100, 116, 139)
                            }),
                    );
                });

                ui.add_space(8.0);
                ui.separator();
                ui.add_space(8.0);

                // 2. Status Badge & Active Info
                ui.vertical_centered(|ui| {
                    if is_running {
                        ui.label(
                            RichText::new(ar("[نشط] الخدمة تعمل — جاهز للاستبدال"))
                                .font(FontId::proportional(14.0))
                                .color(Color32::from_rgb(16, 185, 129))
                                .strong(),
                        );
                    } else {
                        ui.label(
                            RichText::new(ar("[متوقف] الخدمة متوقفة مؤقتاً"))
                                .font(FontId::proportional(14.0))
                                .color(Color32::from_rgb(239, 68, 68))
                                .strong(),
                        );
                    }

                    ui.add_space(4.0);
                    let mode_str = match cur_mode {
                        DirectionMode::Auto => "تلقائي (عربي <-> إنجليزي)",
                        DirectionMode::ForceArabicToEnglish => "إجباري (عربي -> إنجليزي)",
                        DirectionMode::ForceEnglishToArabic => "إجباري (إنجليزي -> عربي)",
                    };
                    ui.label(
                        RichText::new(ar(&format!("وضع التحويل: {}", mode_str)))
                            .font(FontId::proportional(12.0)),
                    );

                    ui.label(
                        RichText::new(ar(&format!("الاختصار الفعّال: {}", hotkey_disp)))
                            .font(FontId::proportional(12.0))
                            .color(Color32::from_rgb(59, 130, 246))
                            .strong(),
                    );
                });

                ui.add_space(12.0);

                // 3. Master Action Buttons
                let button_size = Vec2::new(ui.available_width(), 38.0);

                // Button 1: Toggle Running Service
                let run_btn_text = if is_running {
                    ar("إيقاف مؤقت للخدمة")
                } else {
                    ar("تشغيل الخدمة")
                };

                let run_btn = egui::Button::new(
                    RichText::new(run_btn_text)
                        .font(FontId::proportional(14.0))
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
                    let (msg, col) = if next_state {
                        ("تم تفعيل خدمة الترجمة", StatusColor::Success)
                    } else {
                        ("تم إيقاف خدمة الترجمة مؤقتاً", StatusColor::Warning)
                    };
                    self.state.set_status(msg, col);
                }

                ui.add_space(8.0);

                // Button 2: Windows Autostart Toggle
                let autostart_text = if self.is_autostart {
                    ar("الإقلاع التلقائي مع ويندوز: [مفعّل]")
                } else {
                    ar("الإقلاع التلقائي مع ويندوز: [معطّل]")
                };

                let autostart_btn = egui::Button::new(
                    RichText::new(autostart_text)
                        .font(FontId::proportional(13.0))
                        .strong(),
                );

                if ui.add_sized(button_size, autostart_btn).clicked() {
                    let target = !self.is_autostart;
                    match set_autostart(target) {
                        Ok(_) => {
                            self.is_autostart = target;
                            let msg = if target {
                                "تم تفعيل الإقلاع التلقائي مع ويندوز"
                            } else {
                                "تم تعطيل الإقلاع التلقائي مع ويندوز"
                            };
                            self.state.set_status(msg, StatusColor::Success);
                        }
                        Err(e) => {
                            self.state.set_status(&format!("فشل تعديل الإقلاع: {}", e), StatusColor::Error);
                        }
                    }
                }

                ui.add_space(8.0);

                // Button 3: Theme Mode Toggle
                let theme_text = if is_dark {
                    ar("النمط الحالي: ليلي")
                } else {
                    ar("النمط الحالي: نهاري")
                };

                let theme_btn = egui::Button::new(
                    RichText::new(theme_text)
                        .font(FontId::proportional(13.0)),
                );

                if ui.add_sized(button_size, theme_btn).clicked() {
                    if let Ok(mut cfg) = self.state.config.write() {
                        cfg.is_dark_mode = !cfg.is_dark_mode;
                        let _ = cfg.save();
                    }
                }

                ui.add_space(10.0);

                // 4. Advanced Settings Toggle Button
                let adv_btn_label = if self.show_advanced {
                    ar("[-] إخفاء الإعدادات المتقدمة")
                } else {
                    ar("[+] الإعدادات المتقدمة والتخصيص")
                };

                let adv_toggle_btn = egui::Button::new(
                    RichText::new(adv_btn_label).font(FontId::proportional(12.5)),
                );

                if ui.add_sized(Vec2::new(ui.available_width(), 32.0), adv_toggle_btn).clicked() {
                    self.show_advanced = !self.show_advanced;
                }

                // 5. Advanced Settings Frame (RTL - Right to Left Alignment)
                if self.show_advanced {
                    ui.add_space(6.0);
                    egui::Frame::group(ui.style()).show(ui, |ui| {
                        ui.with_layout(egui::Layout::top_down(egui::Align::RIGHT), |ui| {
                            // Section A: Direction Mode Selection (RTL)
                            ui.label(RichText::new(ar("اتجاه التحويل الإجباري:")).strong());
                            ui.add_space(2.0);

                            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                                let mut selected_mode = cur_mode;
                                ui.selectable_value(&mut selected_mode, DirectionMode::Auto, ar("تلقائي"));
                                ui.selectable_value(&mut selected_mode, DirectionMode::ForceArabicToEnglish, ar("عربي -> إنجليزي"));
                                ui.selectable_value(&mut selected_mode, DirectionMode::ForceEnglishToArabic, ar("إنجليزي -> عربي"));

                                if selected_mode != cur_mode {
                                    if let Ok(mut cfg) = self.state.config.write() {
                                        cfg.direction_mode = selected_mode;
                                        let _ = cfg.save();
                                    }
                                    self.state.set_status("تم تحديث نمط اتجاه الترجمة", StatusColor::Info);
                                }
                            });

                            ui.add_space(8.0);
                            ui.separator();
                            ui.add_space(6.0);

                            // Section B: Hotkey Customizer (RTL)
                            ui.label(RichText::new(ar("تخصيص اختصار لوحة المفاتيح:")).strong());
                            ui.add_space(2.0);

                            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                                egui::ComboBox::from_id_source("hotkey_key_combo")
                                    .selected_text(&self.edit_key_name)
                                    .show_ui(ui, |ui| {
                                        let keys: [(&str, u32); 18] = [
                                            ("Space", 0x20),
                                            ("F1", 0x70), ("F2", 0x71), ("F3", 0x72), ("F4", 0x73),
                                            ("F8", 0x77), ("F9", 0x78), ("F10", 0x79),
                                            ("T", 0x54), ("E", 0x45), ("Q", 0x51), ("R", 0x52),
                                            ("A", 0x41), ("S", 0x53), ("D", 0x44), ("Z", 0x5A),
                                            ("X", 0x58), ("C", 0x43),
                                        ];
                                        for (name, code) in keys {
                                            if ui.selectable_value(&mut self.edit_key_name, name.to_string(), name).clicked() {
                                                self.edit_key_code = code;
                                            }
                                        }
                                    });
                                ui.checkbox(&mut self.edit_shift, "Shift");
                                ui.checkbox(&mut self.edit_alt, "Alt");
                                ui.checkbox(&mut self.edit_ctrl, "Ctrl");
                            });

                            ui.add_space(6.0);

                            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                                if ui.button(ar("حفظ وتطبيق الاختصار")).clicked() {
                                    if let Ok(mut cfg) = self.state.config.write() {
                                        cfg.hotkey_ctrl = self.edit_ctrl;
                                        cfg.hotkey_alt = self.edit_alt;
                                        cfg.hotkey_shift = self.edit_shift;
                                        cfg.hotkey_key_name = self.edit_key_name.clone();
                                        cfg.hotkey_key_code = self.edit_key_code;
                                        let _ = cfg.save();
                                    }
                                    self.state.request_hotkey_reload();
                                    self.state.set_status("تم تحديث الاختصار بنجاح", StatusColor::Success);
                                }

                                if ui.button(ar("استعادة الافتراضي")).clicked() {
                                    self.edit_ctrl = true;
                                    self.edit_alt = true;
                                    self.edit_shift = false;
                                    self.edit_key_name = "Space".to_string();
                                    self.edit_key_code = 0x20;

                                    if let Ok(mut cfg) = self.state.config.write() {
                                        cfg.hotkey_ctrl = true;
                                        cfg.hotkey_alt = true;
                                        cfg.hotkey_shift = false;
                                        cfg.hotkey_key_name = "Space".to_string();
                                        cfg.hotkey_key_code = 0x20;
                                        let _ = cfg.save();
                                    }
                                    self.state.request_hotkey_reload();
                                    self.state.set_status("تمت استعادة الاختصار الافتراضي (Ctrl+Alt+Space)", StatusColor::Info);
                                }
                            });

                            ui.add_space(8.0);
                            ui.separator();
                            ui.add_space(6.0);

                            // Section C: Delays & Sound (RTL)
                            let (mut copy_d, mut paste_d, mut sound) = if let Ok(cfg) = self.state.config.read() {
                                (cfg.copy_delay_ms, cfg.paste_delay_ms, cfg.sound_feedback)
                            } else {
                                (70, 80, true)
                            };

                            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                                ui.label(ar("تأخير النسخ:"));
                                ui.add(egui::Slider::new(&mut copy_d, 30..=200).suffix(" ms"));
                            });

                            ui.add_space(4.0);

                            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                                ui.label(ar("تأخير اللصق:"));
                                ui.add(egui::Slider::new(&mut paste_d, 40..=250).suffix(" ms"));
                            });

                            ui.add_space(4.0);

                            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                                ui.checkbox(&mut sound, ar("تنبيه صوتي عند إتمام الاستبدال"));
                            });

                            if let Ok(mut cfg) = self.state.config.write() {
                                if cfg.copy_delay_ms != copy_d || cfg.paste_delay_ms != paste_d || cfg.sound_feedback != sound {
                                    cfg.copy_delay_ms = copy_d;
                                    cfg.paste_delay_ms = paste_d;
                                    cfg.sound_feedback = sound;
                                    let _ = cfg.save();
                                }
                            }

                            ui.add_space(8.0);
                            ui.separator();
                            ui.add_space(4.0);

                            // Section D: Privacy Notice (RTL)
                            ui.label(
                                RichText::new(ar("ملاحظة الخصوصية: يُرسل النص مشفراً عبر HTTPS إلى Google/MyMemory بدون أي حفظ محلي."))
                                    .font(FontId::proportional(10.0))
                                    .color(Color32::from_rgb(148, 163, 184)),
                            );
                        });
                    });
                }

                ui.add_space(10.0);
                ui.separator();
                ui.add_space(6.0);

                // 6. Dynamic Status Display (Always synchronized)
                let text_color = match status_color {
                    StatusColor::Success => Color32::from_rgb(16, 185, 129),
                    StatusColor::Error => Color32::from_rgb(239, 68, 68),
                    StatusColor::Warning => Color32::from_rgb(245, 158, 11),
                    StatusColor::Info => Color32::from_rgb(59, 130, 246),
                    StatusColor::Neutral => {
                        if is_dark {
                            Color32::from_rgb(203, 213, 225)
                        } else {
                            Color32::from_rgb(51, 65, 85)
                        }
                    }
                };

                ui.vertical_centered(|ui| {
                    ui.label(
                        RichText::new(ar(&status_msg))
                            .font(FontId::proportional(12.5))
                            .color(text_color)
                            .strong(),
                    );
                    ui.add_space(4.0);
                    ui.label(
                        RichText::new("Aetheris Systems © 2026 — v2.1.0")
                            .font(FontId::proportional(10.0))
                            .color(Color32::from_rgb(148, 163, 184)),
                    );
                });
            });
        });
    }
}
