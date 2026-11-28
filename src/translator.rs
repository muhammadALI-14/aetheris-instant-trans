// Zero-Cost Multi-Engine Translation Pipeline
// Aetheris InstantTrans v2.0

use std::time::Duration;
use serde_json::Value;

pub struct Translator {
    agent: ureq::Agent,
}

impl Translator {
    pub fn new() -> Self {
        let agent = ureq::builder()
            .timeout(Duration::from_millis(3500))
            .user_agent("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
            .build();
        Self { agent }
    }

    pub fn translate(&self, text: &str, sl: &str, tl: &str) -> Result<String, String> {
        let clean = text.trim();
        if clean.is_empty() {
            return Ok(String::new());
        }

        // Try Engine 1: Google GTX
        match self.translate_google_gtx(clean, sl, tl) {
            Ok(res) if !res.trim().is_empty() => return Ok(res),
            Err(e) => {
                eprintln!("[TRANSLATOR] Google GTX failed: {}. Falling back to MyMemory...", e);
            }
            _ => {}
        }

        // Try Engine 2: MyMemory API
        match self.translate_mymemory(clean, sl, tl) {
            Ok(res) if !res.trim().is_empty() => return Ok(res),
            Err(e) => {
                eprintln!("[TRANSLATOR] MyMemory failed: {}", e);
            }
            _ => {}
        }

        Err("All translation engines failed or timed out".to_string())
    }

    fn translate_google_gtx(&self, text: &str, sl: &str, tl: &str) -> Result<String, String> {
        let encoded = urlencoding::encode(text);
        let url = format!(
            "https://translate.googleapis.com/translate_a/single?client=gtx&sl={}&tl={}&dt=t&q={}",
            sl, tl, encoded
        );

        let resp = self.agent.get(&url)
            .call()
            .map_err(|e| e.to_string())?;

        let body = resp.into_string().map_err(|e| e.to_string())?;
        let json: Value = serde_json::from_str(&body).map_err(|e| e.to_string())?;

        // Format: [[[ "translated", "original", ... ], ...]]
        if let Some(sentences) = json.get(0).and_then(|v| v.as_array()) {
            let mut out = String::new();
            for sentence in sentences {
                if let Some(part) = sentence.get(0).and_then(|v| v.as_str()) {
                    out.push_str(part);
                }
            }
            if !out.is_empty() {
                return Ok(out);
            }
        }

        Err("Unexpected Google GTX JSON structure".to_string())
    }

    fn translate_mymemory(&self, text: &str, sl: &str, tl: &str) -> Result<String, String> {
        let encoded = urlencoding::encode(text);
        let url = format!(
            "https://api.mymemory.translated.net/get?q={}&langpair={}|{}",
            encoded, sl, tl
        );

        let resp = self.agent.get(&url)
            .call()
            .map_err(|e| e.to_string())?;

        let body = resp.into_string().map_err(|e| e.to_string())?;
        let json: Value = serde_json::from_str(&body).map_err(|e| e.to_string())?;

        if let Some(res_data) = json.get("responseData") {
            if let Some(translated) = res_data.get("translatedText").and_then(|v| v.as_str()) {
                return Ok(translated.to_string());
            }
        }

        Err("Unexpected MyMemory JSON structure".to_string())
    }
}
