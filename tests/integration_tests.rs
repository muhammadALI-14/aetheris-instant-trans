// Comprehensive Integration & Unit Tests for Aetheris InstantTrans v2.1.0
// CDOS Gate 3 - Release Verification

use aetheris_instant_trans::autostart::{is_autostart_enabled, set_autostart};
use aetheris_instant_trans::config::AppConfig;
use aetheris_instant_trans::detector::{
    detect_direction, detect_direction_with_mode, DirectionMode, TranslationDirection,
};
use aetheris_instant_trans::translator::Translator;

#[test]
fn test_arabic_detection() {
    let sample = "مشروع الترجمة الفورية السحرية";
    let dir = detect_direction(sample);
    assert_eq!(dir, TranslationDirection::ArabicToEnglish);
    assert_eq!(dir.source_code(), "ar");
    assert_eq!(dir.target_code(), "en");
}

#[test]
fn test_english_detection() {
    let sample = "High performance Rust translation engine";
    let dir = detect_direction(sample);
    assert_eq!(dir, TranslationDirection::EnglishToArabic);
    assert_eq!(dir.source_code(), "en");
    assert_eq!(dir.target_code(), "ar");
}

#[test]
fn test_ratio_detection_mixed_text() {
    // Mostly English with single Arabic word (< 30% Arabic) -> English to Arabic
    let sample_mostly_en = "The word سلام in English text";
    assert_eq!(detect_direction(sample_mostly_en), TranslationDirection::EnglishToArabic);

    // Mostly Arabic with single English word (>= 30% Arabic) -> Arabic to English
    let sample_mostly_ar = "مشروع Aetheris الجديد للترجمة";
    assert_eq!(detect_direction(sample_mostly_ar), TranslationDirection::ArabicToEnglish);
}

#[test]
fn test_force_direction_mode() {
    let sample_en = "Hello World";
    assert_eq!(
        detect_direction_with_mode(sample_en, DirectionMode::ForceArabicToEnglish),
        TranslationDirection::ArabicToEnglish
    );

    let sample_ar = "مرحبا بالعالم";
    assert_eq!(
        detect_direction_with_mode(sample_ar, DirectionMode::ForceEnglishToArabic),
        TranslationDirection::EnglishToArabic
    );
}

#[test]
fn test_config_serialization_roundtrip() {
    let mut config = AppConfig::default();
    config.copy_delay_ms = 95;
    config.paste_delay_ms = 110;
    config.hotkey_key_name = "F9".to_string();
    config.hotkey_key_code = 0x78;
    config.direction_mode = DirectionMode::ForceArabicToEnglish;

    let json = serde_json::to_string(&config).expect("Serialization failed");
    let deserialized: AppConfig = serde_json::from_str(&json).expect("Deserialization failed");

    assert_eq!(config, deserialized);
    assert_eq!(deserialized.hotkey_display(), "Ctrl + Alt + F9");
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
    let has_presentation_forms = reshaped
        .chars()
        .any(|c| ('\u{FB50}'..='\u{FDFF}').contains(&c) || ('\u{FE70}'..='\u{FEFC}').contains(&c));
    assert!(
        has_presentation_forms,
        "Reshaped string must contain Arabic Presentation Forms ligatures"
    );
}

#[test]
#[ignore = "External network call: Google GTX & MyMemory endpoints"]
fn test_live_translation_arabic_to_english() {
    let translator = Translator::new();
    let res = translator.translate("مرحبا", "ar", "en");
    assert!(res.is_ok(), "Translation failed: {:?}", res.err());
    let translated = res.unwrap().to_lowercase();
    assert!(
        translated.contains("hello") || translated.contains("welcome"),
        "Unexpected translation: {}",
        translated
    );
}

#[test]
#[ignore = "External network call: Google GTX & MyMemory endpoints"]
fn test_live_translation_english_to_arabic() {
    let translator = Translator::new();
    let res = translator.translate("Hello", "en", "ar");
    assert!(res.is_ok(), "Translation failed: {:?}", res.err());
    let translated = res.unwrap();
    assert!(
        translated.contains("مرحب") || translated.contains("أهل"),
        "Unexpected translation: {}",
        translated
    );
}

#[test]
#[ignore = "Modifies system Registry HKCU\\Run"]
fn test_registry_autostart_toggle() {
    let enable_res = set_autostart(true);
    assert!(enable_res.is_ok(), "Failed to enable autostart: {:?}", enable_res.err());
    assert!(is_autostart_enabled(), "Autostart should be reported as enabled");

    let disable_res = set_autostart(false);
    assert!(disable_res.is_ok(), "Failed to disable autostart: {:?}", disable_res.err());
    assert!(!is_autostart_enabled(), "Autostart should be reported as disabled");
}
