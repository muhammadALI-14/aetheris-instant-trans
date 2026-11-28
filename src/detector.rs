// Bidirectional Language Sensing Module
// Aetheris InstantTrans v2.1.0

use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub enum DirectionMode {
    Auto,
    ForceArabicToEnglish,
    ForceEnglishToArabic,
}

impl DirectionMode {
    #[allow(dead_code)]
    pub fn label_ar(&self) -> &'static str {
        match self {
            DirectionMode::Auto => "تلقائي (عربي <-> إنجليزي)",
            DirectionMode::ForceArabicToEnglish => "عربي -> إنجليزي (إجباري)",
            DirectionMode::ForceEnglishToArabic => "إنجليزي -> عربي (إجباري)",
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum TranslationDirection {
    ArabicToEnglish,
    EnglishToArabic,
}

impl TranslationDirection {
    pub fn source_code(&self) -> &'static str {
        match self {
            TranslationDirection::ArabicToEnglish => "ar",
            TranslationDirection::EnglishToArabic => "en",
        }
    }

    pub fn target_code(&self) -> &'static str {
        match self {
            TranslationDirection::ArabicToEnglish => "en",
            TranslationDirection::EnglishToArabic => "ar",
        }
    }

    pub fn label_ar(&self) -> &'static str {
        match self {
            TranslationDirection::ArabicToEnglish => "عربي -> إنجليزي",
            TranslationDirection::EnglishToArabic => "إنجليزي -> عربي",
        }
    }
}

#[allow(dead_code)]
pub fn detect_direction(text: &str) -> TranslationDirection {
    detect_direction_with_mode(text, DirectionMode::Auto)
}

pub fn detect_direction_with_mode(text: &str, mode: DirectionMode) -> TranslationDirection {
    match mode {
        DirectionMode::ForceArabicToEnglish => TranslationDirection::ArabicToEnglish,
        DirectionMode::ForceEnglishToArabic => TranslationDirection::EnglishToArabic,
        DirectionMode::Auto => {
            let mut arabic_count = 0usize;
            let mut latin_count = 0usize;

            for ch in text.chars() {
                match ch {
                    '\u{0600}'..='\u{06FF}'
                    | '\u{0750}'..='\u{077F}'
                    | '\u{08A0}'..='\u{08FF}'
                    | '\u{FB50}'..='\u{FDFF}'
                    | '\u{FE70}'..='\u{FEFF}' => {
                        arabic_count += 1;
                    }
                    'a'..='z' | 'A'..='Z' => {
                        latin_count += 1;
                    }
                    _ => {}
                }
            }

            let total_letters = arabic_count + latin_count;
            if total_letters == 0 {
                return TranslationDirection::ArabicToEnglish;
            }

            let arabic_ratio = (arabic_count as f64) / (total_letters as f64);
            // Threshold: If Arabic letters >= 30% of total letters -> translate Arabic to English
            if arabic_ratio >= 0.30 {
                TranslationDirection::ArabicToEnglish
            } else {
                TranslationDirection::EnglishToArabic
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_arabic_detection() {
        let dir = detect_direction("مرحبا بك في عالم الذكاء الاصطناعي");
        assert_eq!(dir, TranslationDirection::ArabicToEnglish);
    }

    #[test]
    fn test_english_detection() {
        let dir = detect_direction("Hello world and welcome to Aetheris");
        assert_eq!(dir, TranslationDirection::EnglishToArabic);
    }

    #[test]
    fn test_mixed_dominant_arabic() {
        let dir = detect_direction("نظام Aetheris هو الأفضل بلا منازع");
        assert_eq!(dir, TranslationDirection::ArabicToEnglish);
    }

    #[test]
    fn test_mixed_dominant_english() {
        let dir = detect_direction("Aetheris system is running on Windows perfectly مرحبا");
        assert_eq!(dir, TranslationDirection::EnglishToArabic);
    }

    #[test]
    fn test_force_modes() {
        assert_eq!(
            detect_direction_with_mode("Hello", DirectionMode::ForceArabicToEnglish),
            TranslationDirection::ArabicToEnglish
        );
        assert_eq!(
            detect_direction_with_mode("مرحبا", DirectionMode::ForceEnglishToArabic),
            TranslationDirection::EnglishToArabic
        );
    }
}
