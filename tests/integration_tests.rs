// Comprehensive Integration Tests for Aetheris InstantTrans v2.0
// CDOS Gate 3 - Release Verification

use aetheris_instant_trans::detector::{detect_direction, TranslationDirection};
use aetheris_instant_trans::translator::Translator;
use aetheris_instant_trans::autostart::{is_autostart_enabled, set_autostart};

#[test]
fn test_arabic_to_english_detection() {
    let sample = "مشروع الترجمة الفورية السحرية";
    let dir = detect_direction(sample);
    assert_eq!(dir, TranslationDirection::ArabicToEnglish);
    assert_eq!(dir.source_code(), "ar");
    assert_eq!(dir.target_code(), "en");
}

#[test]
fn test_english_to_arabic_detection() {
    let sample = "High performance Rust translation engine";
    let dir = detect_direction(sample);
    assert_eq!(dir, TranslationDirection::EnglishToArabic);
    assert_eq!(dir.source_code(), "en");
    assert_eq!(dir.target_code(), "ar");
}

#[test]
fn test_live_translation_arabic_to_english() {
    let translator = Translator::new();
    let res = translator.translate("مرحبا", "ar", "en");
    assert!(res.is_ok(), "Translation failed: {:?}", res.err());
    let translated = res.unwrap().to_lowercase();
    assert!(translated.contains("hello") || translated.contains("welcome"), 
            "Unexpected translation: {}", translated);
}

#[test]
fn test_live_translation_english_to_arabic() {
    let translator = Translator::new();
    let res = translator.translate("Hello", "en", "ar");
    assert!(res.is_ok(), "Translation failed: {:?}", res.err());
    let translated = res.unwrap();
    assert!(translated.contains("مرحب") || translated.contains("أهل"), 
            "Unexpected translation: {}", translated);
}

#[test]
fn test_registry_autostart_toggle() {
    // 1. Enable autostart
    let enable_res = set_autostart(true);
    assert!(enable_res.is_ok(), "Failed to enable autostart: {:?}", enable_res.err());
    assert!(is_autostart_enabled(), "Autostart should be reported as enabled");

    // 2. Disable autostart
    let disable_res = set_autostart(false);
    assert!(disable_res.is_ok(), "Failed to disable autostart: {:?}", disable_res.err());
    assert!(!is_autostart_enabled(), "Autostart should be reported as disabled");
}

#[test]
fn test_font_arabic_support() {
    let font_paths = [
        ("segoeui", r"C:\Windows\Fonts\segoeui.ttf"),
        ("tahoma", r"C:\Windows\Fonts\tahoma.ttf"),
        ("arial", r"C:\Windows\Fonts\arial.ttf"),
    ];
    let mut loaded = 0;
    for (name, path) in &font_paths {
        if let Ok(bytes) = std::fs::read(path) {
            println!("Font {} length: {} KB", name, bytes.len() / 1024);
            assert!(bytes.len() > 100_000, "Font {} is too small", name);
            loaded += 1;
        }
    }
    assert!(loaded >= 1, "At least one system font must be available");
}

#[test]
fn test_arabic_shaping_and_reversal() {
    let raw = "الترجمة الفورية";
    assert!(autonomo_arabic_reshaper::contains_arabic_letters(raw));
    let reshaped = autonomo_arabic_reshaper::reshape_arabic(raw);
    assert!(!reshaped.is_empty());
    // Reshaped string should contain Arabic Presentation Forms (e.g. \u{FE80}..\u{FEFC})
    let has_presentation_forms = reshaped.chars().any(|c| ('\u{FB50}'..='\u{FDFF}').contains(&c) || ('\u{FE70}'..='\u{FEFC}').contains(&c));
    assert!(has_presentation_forms, "Reshaped string must contain Arabic Presentation Forms ligatures");
}
