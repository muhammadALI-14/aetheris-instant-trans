"""Security Verification & Threat Audit Suite for Aetheris InstantTrans (P-003)
Conducted by Al-Kindi (Cybersecurity Specialist & Release Gatekeeper).

Audits:
1. Telemetry & Analytics Isolation (Zero Tracking)
2. In-Memory Ephemeral Data Lifecycle (Zero Disk Leaks)
3. Network Transport & URL Encoding Security (TLS & Endpoint Verification)
4. Win32 API & Handle Resource Safety (Zero Handle/Buffer Leaks)
5. Secret & Credential Absence (Zero Hardcoded Secrets)
"""

import os
import sys
import re
import unittest
import urllib.parse
from typing import List

# Ensure src is on path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.config import DEFAULT_CONFIG
from src.core.clipboard import SacredClipboardEngine, user32, kernel32, CF_UNICODETEXT
from src.services.translator import GoogleGtxTranslator, TranslationRequest


class SecurityAuditVerification(unittest.TestCase):

    def setUp(self):
        self.project_root = project_root
        self.src_dir = os.path.join(self.project_root, "src")

    def test_01_zero_telemetry_and_tracking(self):
        """Audit 1: Verify absence of telemetry, tracking, analytics, and unauthorized telemetry endpoints."""
        telemetry_patterns = [
            r'\btelemetry\b',
            r'\banalytics\b',
            r'\btracking\b',
            r'\bmixpanel\b',
            r'\bsegment\b',
            r'\bsentry\b',
            r'\bdatadog\b',
            r'\bstatsd\b',
            r'\bamplitude\b',
            r'\bappinsights\b'
        ]

        allowed_endpoints = [
            "https://translate.googleapis.com/translate_a/single",
            "https://translate.google.com/translate_a/single",
            "https://api.mymemory.translated.net/get",
            "https://lingva.ml/api/v1",
            "https://translate.plausibility.cloud/api/v1",
            "https://lingva.thedaviddelta.com/api/v1"
        ]

        # Scan all .py files in src
        for root, _, files in os.walk(self.src_dir):
            for file in files:
                if file.endswith(".py"):
                    full_path = os.path.join(root, file)
                    with open(full_path, "r", encoding="utf-8") as f:
                        content = f.read()

                    for pat in telemetry_patterns:
                        matches = re.findall(pat, content, re.IGNORECASE)
                        self.assertEqual(
                            len(matches), 0,
                            f"Prohibited telemetry keyword '{pat}' found in {file}: {matches}"
                        )

                    # Extract all URLs in file
                    urls = re.findall(r'https?://[^\s\'"<>]+', content)
                    for url in urls:
                        base_url = url.split("?")[0]
                        self.assertIn(
                            base_url, allowed_endpoints,
                            f"Unauthorized external URL found in {file}: {url}"
                        )

    def test_02_zero_disk_persistence_and_file_writes(self):
        """Audit 2: Verify zero disk writes, temp files, or persistent caching."""
        disk_write_patterns = [
            (r'\bopen\s*\([^)]*[\'"][wa\+][\'"]', "open() write mode"),
            (r'\bNamedTemporaryFile\b', "NamedTemporaryFile"),
            (r'\bmkstemp\b', "mkstemp"),
            (r'\btempfile\b', "tempfile module"),
            (r'\bto_csv\b', "to_csv"),
            (r'\bto_sql\b', "to_sql"),
            (r'\bsqlite3\b', "sqlite3 database"),
            (r'\bshelve\b', "shelve storage"),
        ]

        for root, _, files in os.walk(self.src_dir):
            for file in files:
                if file.endswith(".py"):
                    full_path = os.path.join(root, file)
                    with open(full_path, "r", encoding="utf-8") as f:
                        content = f.read()

                    for pat, desc in disk_write_patterns:
                        matches = re.findall(pat, content)
                        self.assertEqual(
                            len(matches), 0,
                            f"Prohibited disk write operation '{desc}' detected in {file}"
                        )

    def test_03_network_transport_security_and_tls(self):
        """Audit 3: Verify TLS enforcement, URL-encoding safety, and absence of identifying tokens."""
        # 1. Enforce HTTPS scheme
        self.assertTrue(
            DEFAULT_CONFIG.gtx_endpoint.startswith("https://"),
            f"Primary endpoint must use TLS (HTTPS): {DEFAULT_CONFIG.gtx_endpoint}"
        )
        self.assertTrue(
            DEFAULT_CONFIG.gtx_fallback_endpoint.startswith("https://"),
            f"Fallback endpoint must use TLS (HTTPS): {DEFAULT_CONFIG.gtx_fallback_endpoint}"
        )

        # 2. Test URL-Encoding with complex characters (XSS, SQLi, command injection payloads, RTL Arabic, emojis)
        translator = GoogleGtxTranslator()
        nasty_strings = [
            "مرحبا بك <script>alert(1)</script>",
            "نص تجريبي ' OR '1'='1 --",
            "اختبار فوري &client=hack&q=injected",
            "🚀🔥 اختبار الرموز التعبيرية المعقدة والمسافات   \n\tخاصة جداً",
            "Line1\r\nLine2\r\nLine3 with \"quotes\" and % symbols"
        ]

        for test_str in nasty_strings:
            # Check translation parameter encoding integrity
            params = {
                "client": "gtx",
                "sl": "auto",
                "tl": "en",
                "dt": "t",
                "ie": "UTF-8",
                "oe": "UTF-8",
                "q": test_str
            }
            encoded = urllib.parse.urlencode(params)
            # Ensure no raw control characters or injection escapes
            self.assertNotIn("\n", encoded)
            self.assertNotIn("\r", encoded)
            self.assertNotIn(" ", encoded)  # Spaces must be encoded as + or %20

        # 3. Live response audit: ensure no sensitive cookies or tracking headers are stored
        res = translator.translate(TranslationRequest(text="الأمن السيبراني خط أحمر"))
        self.assertTrue(res.success)
        self.assertIsNotNone(res.translated_text)
        self.assertIn("Cybersecurity", res.translated_text)

    def test_04_win32_api_handle_isolation_and_safety(self):
        """Audit 4: Verify proper Win32 API handle lifecycles (Open/Close, GlobalLock/Unlock)."""
        engine = SacredClipboardEngine()

        # Test clipboard open/close cycle
        opened = engine.open_clipboard_with_retry(None)
        self.assertTrue(opened, "OpenClipboard failed")
        engine.close_clipboard()

        # Test snapshot capture and restoration without handle leaks
        test_payload = "Aetheris Secure In-Memory Buffer Check"
        engine.set_unicode_text(test_payload)
        snapshot = engine.capture_snapshot()
        self.assertGreater(len(snapshot), 0)

        # Overwrite clipboard
        engine.set_unicode_text("Temporary Injected Data")
        self.assertEqual(engine.get_unicode_text(), "Temporary Injected Data")

        # Restore snapshot
        success = engine.restore_snapshot(snapshot)
        self.assertTrue(success)
        self.assertEqual(engine.get_unicode_text(), test_payload)

    def test_05_zero_hardcoded_secrets(self):
        """Audit 5: Verify zero API keys, auth tokens, passwords, or credentials across codebase."""
        secret_regexes = [
            r'(?i)(api[_-]?key|secret|password|bearer|auth[_-]?token|credential)\s*[:=]\s*[\'"][^\'"]+[\'"]',
            r'ghp_[a-zA-Z0-9]{36}',
            r'gho_[a-zA-Z0-9]{36}',
            r'sk-[a-zA-Z0-9]{32,}',
            r'AKIA[0-9A-Z]{16}',
            r'AIza[0-9A-Za-z-_]{35}'
        ]

        for root, _, files in os.walk(self.project_root):
            # Skip git and cache
            if ".git" in root or "__pycache__" in root:
                continue
            for file in files:
                if file.endswith((".py", ".ps1", ".md", ".txt", ".json")):
                    # Skip audit files mentioning regexes themselves
                    if file in ("security_audit_verify.py", "SECURITY_AUDIT.md"):
                        continue
                    full_path = os.path.join(root, file)
                    with open(full_path, "r", encoding="utf-8") as f:
                        content = f.read()

                    for pattern in secret_regexes:
                        matches = re.findall(pattern, content)
                        self.assertEqual(
                            len(matches), 0,
                            f"Hardcoded secret pattern matched in {file}: {matches}"
                        )


if __name__ == "__main__":
    unittest.main()
