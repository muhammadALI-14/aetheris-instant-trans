// Bidirectional Language Sensing Module
// Aetheris InstantTrans v2.0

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

    if arabic_count > 0 {
        TranslationDirection::ArabicToEnglish
    } else if latin_count > 0 {
        TranslationDirection::EnglishToArabic
    } else {
        TranslationDirection::ArabicToEnglish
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
}
