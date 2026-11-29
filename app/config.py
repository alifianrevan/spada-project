"""Konfigurasi aplikasi PustakaAI (Modul 11 & Modul 13)."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
STATIC_DIR = BASE_DIR / "static"

DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
DEFAULT_EMBEDDING_MODEL = "gemini-embedding-001"
DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"
FALLBACK_GEMINI_MODELS = (
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.5-flash",
    "gemini-3.8-flash",
)
FALLBACK_EMBEDDING_MODELS = (
    "gemini-embedding-001",
    "gemini-embedding-2",
)
FALLBACK_GROQ_MODELS = (
    "openai/gpt-oss-120b",
    "qwen/qwen3.8-27b",
    "openai/gpt-oss-20b",
)

load_dotenv(BASE_DIR / ".env", override=True)

GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL
GEMINI_EMBEDDING_MODEL: str = (
    os.getenv("GEMINI_EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL).strip()
    or DEFAULT_EMBEDDING_MODEL
)


def get_gemini_model() -> str:
    """Mengambil nama model chat aktif dari environment."""
    return os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL


def get_embedding_model() -> str:
    """Mengambil nama model embedding aktif dari environment."""
    return (
        os.getenv("GEMINI_EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL).strip()
        or DEFAULT_EMBEDDING_MODEL
    )


def get_model_candidates() -> list[str]:
    """Daftar model chat terurut: model utama diikuti kandidat fallback."""
    primary = get_gemini_model()
    seen: list[str] = [primary]
    for m in FALLBACK_GEMINI_MODELS:
        if m not in seen:
            seen.append(m)
    return seen


def get_embedding_candidates() -> list[str]:
    """Daftar model embedding terurut: model utama diikuti kandidat fallback."""
    primary = get_embedding_model()
    seen: list[str] = [primary]
    for m in FALLBACK_EMBEDDING_MODELS:
        if m not in seen:
            seen.append(m)
    return seen

# Estimasi tarif USD per 1 juta token (referensi Gemini 2.5 Flash untuk perhitungan biaya Modul 13)
PRICE_INPUT_PER_1M_USD = 0.15
PRICE_OUTPUT_PER_1M_USD = 0.60
USD_TO_IDR = 16000.0


def has_valid_gemini_key() -> bool:
    """Memeriksa apakah GEMINI_API_KEY sudah diisi secara valid."""
    key = os.getenv("GEMINI_API_KEY", "").strip()
    return bool(key) and key != "YOUR_API_KEY_HERE" and len(key) > 10


def has_valid_groq_key() -> bool:
    """Memeriksa apakah GROQ_API_KEY sudah diisi secara valid."""
    key = os.getenv("GROQ_API_KEY", "").strip()
    return bool(key) and key != "YOUR_GROQ_API_KEY_HERE" and len(key) > 10


def has_valid_api_key() -> bool:
    """Memeriksa apakah minimal satu API key (Groq atau Gemini) sudah diisi."""
    return has_valid_groq_key() or has_valid_gemini_key()


def get_groq_model() -> str:
    """Mengambil nama model Groq aktif dari environment."""
    return os.getenv("GROQ_MODEL", DEFAULT_GROQ_MODEL).strip() or DEFAULT_GROQ_MODEL


def get_groq_model_candidates() -> list[str]:
    """Daftar model Groq terurut: model utama diikuti kandidat fallback."""
    primary = get_groq_model()
    seen: list[str] = [primary]
    for m in FALLBACK_GROQ_MODELS:
        if m not in seen:
            seen.append(m)
    return seen


def estimate_cost_idr(prompt_tokens: int, output_tokens: int) -> dict:
    """Menghitung perkiraan biaya pemanggilan LLM dalam USD dan IDR (Modul 13)."""
    usd = (
        (prompt_tokens / 1_000_000) * PRICE_INPUT_PER_1M_USD
        + (output_tokens / 1_000_000) * PRICE_OUTPUT_PER_1M_USD
    )
    idr = usd * USD_TO_IDR
    return {
        "usd": round(usd, 6),
        "idr": round(idr, 2),
    }
