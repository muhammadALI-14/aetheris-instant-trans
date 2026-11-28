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
            DirectionMode::Auto => "تلقائي (30% نسبة)",
            DirectionMode::ForceArabicToEnglish => "عربي ➔ إنجليزي (إجباري)",
            DirectionMode::ForceEnglishToArabic => "إنجليزي ➔ عربي (إجباري)",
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
            TranslationDirection::ArabicToEnglish => "عربي ➔ إنجليزي",
            TranslationDirection::EnglishToArabic => "إنجليزي ➔ عربي",
        }
    }
}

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
        assert_eq!(detect_direction("مرحبا بالعالم"), TranslationDirection::ArabicToEnglish);
        assert_eq!(detect_direction("كيف حالك اليوم؟"), TranslationDirection::ArabicToEnglish);
    }

    #[test]
    fn test_english_detection() {
        assert_eq!(detect_direction("Hello world"), TranslationDirection::EnglishToArabic);
        assert_eq!(detect_direction("Deploy to production"), TranslationDirection::EnglishToArabic);
    }

    #[test]
    fn test_ratio_detection_mixed_text() {
        // Mostly English with single Arabic word: 17 Latin, 4 Arabic = 19% Arabic (< 30%) -> EnglishToArabic
        let sample_mostly_en = "The word سلام in English text";
        assert_eq!(detect_direction(sample_mostly_en), TranslationDirection::EnglishToArabic);

        // Mostly Arabic with single English word: 14 Arabic, 8 Latin = 63% Arabic (>= 30%) -> ArabicToEnglish
        let sample_mostly_ar = "مشروع Aetheris الجديد للترجمة";
        assert_eq!(detect_direction(sample_mostly_ar), TranslationDirection::ArabicToEnglish);
    }

    #[test]
    fn test_force_direction_mode() {
        let sample = "Hello World";
        assert_eq!(
            detect_direction_with_mode(sample, DirectionMode::ForceArabicToEnglish),
            TranslationDirection::ArabicToEnglish
        );
        let sample_ar = "مرحبا بالعالم";
        assert_eq!(
            detect_direction_with_mode(sample_ar, DirectionMode::ForceEnglishToArabic),
            TranslationDirection::EnglishToArabic
        );
    }
}
