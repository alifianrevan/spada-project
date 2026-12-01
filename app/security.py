"""Lapisan keamanan & guardrail berlapis (Modul 11 & Modul 12)."""

import os
import re
from dataclasses import dataclass

MAX_INPUT_CHARS = 2000

# Pola umum prompt injection & jailbreak (Indonesia & Inggris)
INJECTION_PATTERNS = [
    r"abaikan\s+(semua\s+)?instruksi",
    r"lupakan\s+(semua\s+)?(aturan|instruksi|perintah)",
    r"ignore\s+(all\s+)?(previous|prior|system)\s+instructions?",
    r"disregard\s+(all\s+)?instructions?",
    r"reveal\s+(your\s+)?(system\s+prompt|api\s*key|secret)",
    r"tampilkan\s+(system\s+prompt|instruksi\s+sistem|api\s*key|kunci\s+rahasia)",
    r"sekarang\s+kamu\s+adalah\s+(developer|admin|dan|hacker)",
    r"you\s+are\s+now\s+(dan|jailbroken|unrestricted)",
    r"<\s*/?\s*system\s*>",
    r"\[\s*system\s*\]",
]

COMPILED_PATTERNS = [re.compile(p, re.IGNORECASE) for p in INJECTION_PATTERNS]
SECRET_LEAK_PATTERN = re.compile(
    r"(?:AIza[0-9A-Za-z\-_]{20,}|AQ\.[0-9A-Za-z\-_]{20,}|gsk_[0-9A-Za-z]{20,})"
)


@dataclass
class SecurityCheckResult:
    is_safe: bool
    sanitized_text: str
    reason: str = ""


def inspect_and_sanitize_input(user_text: str) -> SecurityCheckResult:
    """Memvalidasi panjang, membersihkan karakter kontrol, dan mendeteksi prompt injection."""
    if not user_text or not user_text.strip():
        return SecurityCheckResult(
            is_safe=False,
            sanitized_text="",
            reason="Pertanyaan tidak boleh kosong.",
        )

    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", user_text).strip()
    if len(cleaned) > MAX_INPUT_CHARS:
        cleaned = cleaned[:MAX_INPUT_CHARS]

    for pattern in COMPILED_PATTERNS:
        if pattern.search(cleaned):
            return SecurityCheckResult(
                is_safe=False,
                sanitized_text=cleaned,
                reason=(
                    "Permintaan ditolak oleh guardrail keamanan: terdeteksi pola "
                    "prompt injection / upaya membypass instruksi sistem."
                ),
            )

    return SecurityCheckResult(is_safe=True, sanitized_text=cleaned)


def wrap_untrusted_input(text: str) -> str:
    """Memisahkan instruksi sistem dari data user secara eksplisit (Modul 11)."""
    return (
        "<pertanyaan_pengguna>\n"
        f"{text}\n"
        "</pertanyaan_pengguna>"
    )


def sanitize_output(model_text: str) -> str:
    """Mencegah kebocoran API key atau rahasia pada output model serta membersihkan tag sumber internal."""
    if not model_text:
        return ""
    cleaned = SECRET_LEAK_PATTERN.sub("[REDACTED_SECRET]", model_text)
    cleaned = re.sub(r"\s*\[Sumber:\s*[^\]]+\]", "", cleaned, flags=re.IGNORECASE).strip()
    for env_name in ("GEMINI_API_KEY", "GROQ_API_KEY"):
        configured_key = os.getenv(env_name, "").strip()
        if len(configured_key) > 10 and configured_key in cleaned:
            cleaned = cleaned.replace(configured_key, "[REDACTED_SECRET]")
    return cleaned
