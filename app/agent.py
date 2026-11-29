"""Orkestrator Agent PustakaAI: Chaining, RAG, Tool Calling, Vision & Telemetry (Modul 6-13)."""

import inspect
import json
import os
import re
import time
from typing import Any, Optional
import httpx
from google import genai
from google.genai import types

from app.config import (
    estimate_cost_idr,
    get_gemini_model,
    get_groq_model,
    get_groq_model_candidates,
    get_model_candidates,
    has_valid_api_key,
    has_valid_gemini_key,
    has_valid_groq_key,
)
from app.prompts import ACTIVE_PROMPT_VERSION, PROMPT_VERSIONS, build_rag_prompt
from app.rag import rag_engine
from app.security import (
    inspect_and_sanitize_input,
    sanitize_output,
    wrap_untrusted_input,
)
from app.tools import (
    AVAILABLE_TOOLS,
    cari_katalog_buku,
    cek_aturan_peminjaman,
    daftar_katalog_buku,
    hitung_denda_keterlambatan,
)

# Log telemetri in-memory untuk dashboard biaya & observabilitas (Modul 13)
METRICS_LOG: list[dict[str, Any]] = []

# Status konektivitas Gemini API terakhir yang teramati
LAST_API_STATUS: dict[str, Any] = {
    "reachable": None,
    "model": get_gemini_model(),
    "detail": "",
}


def _has_any_term(low: str, tokens: set[str], terms: tuple[str, ...]) -> bool:
    for term in terms:
        if " " in term or "-" in term:
            if re.search(rf"\b{re.escape(term)}\b", low):
                return True
        elif term in tokens:
            return True
    return False


def _classify_intent_step(text: str, has_image: bool) -> str:
    """Langkah 1 Prompt Chaining: mengklasifikasikan intent secara cepat & deterministik."""
    low = text.lower()
    if has_image:
        return "multimodal_vision_katalog"
    tokens = set(re.findall(r"[a-z0-9]+", low))

    if _has_any_term(low, tokens, (
        "denda", "dendanya", "telat", "terlambat", "tunggakan", "duit",
        "kena brp", "kena berapa", "bayar denda",
    )):
        return "kalkulasi_denda"

    if _has_any_term(low, tokens, (
        "judul", "penulis", "pengarang", "karangan", "rak", "stok", "stoknya",
        "tersedia", "isbn", "katalog", "novel", "bacaan", "rekomendasi", "rekomen",
        "rekomendasikan", "pemula", "mulai baca", "suka baca", "kamus", "kbbi",
        "cari buku", "cariin buku", "carikan buku", "nyari buku", "daftar buku",
        "status buku", "statusnya",
    )):
        return "pencarian_katalog"

    if (
        "buku" in tokens
        and re.search(r"\b(?:bisa|boleh|masih)\s+dipinjam\b", low)
        and not _has_any_term(low, tokens, (
            "mahasiswa", "s1", "s2", "s3", "d3", "dosen", "pasca", "pascasarjana",
            "umum", "tamu", "anggota", "keanggotaan", "pulang", "membawa pulang",
            "dibawa pulang", "bawa pulang", "perpanjang", "diperpanjang",
            "perpanjangan", "reservasi", "booking", "kuota", "durasi", "lama",
        ))
    ):
        return "pencarian_katalog"

    if _has_any_term(low, tokens, (
        "pinjam", "pinjem", "minjem", "dipinjam", "meminjam", "peminjaman",
        "kuota", "perpanjang", "perpanjangan", "jam", "buka", "tutup",
        "anggota", "keanggotaan", "bebas pustaka", "wi-fi", "wifi", "aturan",
        "tata tertib", "balikin", "kembaliin", "ngembaliin", "pengembalian",
        "reservasi", "booking", "operasional", "jadwal", "libur", "sabtu",
        "minggu", "jumat", "senin", "weekend", "syarat", "wisuda", "yudisium",
        "skripsi", "tesis", "jurnal", "ejournal", "e-journal", "e-book", "ebook",
        "sso", "kopi", "ngopi", "makan", "makanan", "minum", "minuman", "jajan",
        "loker", "titip", "penitipan", "diskusi", "difabel", "kursi roda",
        "hilang", "ilang", "rusak", "sobek", "robek", "usul", "usulan",
        "mengusulkan", "pengadaan", "bawa pulang", "dibawa pulang", "membawa pulang",
        "ruang koleksi", "ruang baca", "tenggat", "jatuh tempo",
    )):
        return "informasi_layanan_sop"

    if _has_any_term(low, tokens, (
        "buku", "bukunya", "koleksi", "referensi", "cari", "cariin", "carikan",
        "nyari", "saran", "saranin", "raknya", "penulisnya", "judulnya",
    )):
        return "pencarian_katalog"

    return "umum_perpustakaan"


def _get_client() -> Optional[genai.Client]:
    if not has_valid_gemini_key():
        return None
    return genai.Client(
        api_key=os.getenv("GEMINI_API_KEY"),
        http_options={"timeout": 20000},
    )


_GROQ_TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "cari_katalog_buku",
            "description": "Mencari buku di katalog perpustakaan berdasarkan judul, penulis, kategori, atau ISBN.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Kata kunci pencarian (judul, penulis, kategori, atau ISBN)."},
                    "hanya_tersedia": {"type": "boolean", "description": "Jika True, hanya tampilkan buku dengan stok > 0."},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "daftar_katalog_buku",
            "description": "Menampilkan daftar koleksi buku di katalog perpustakaan untuk pertanyaan rekomendasi umum atau daftar koleksi.",
            "parameters": {
                "type": "object",
                "properties": {
                    "kategori": {"type": "string", "description": "Filter opsional kategori buku."},
                    "hanya_tersedia": {"type": "boolean", "description": "Jika True, hanya tampilkan buku dengan stok > 0."},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "hitung_denda_keterlambatan",
            "description": "Menghitung estimasi denda keterlambatan pengembalian buku (Rp 1.000/hari/buku, maks Rp 50.000/buku).",
            "parameters": {
                "type": "object",
                "properties": {
                    "jumlah_hari_terlambat": {"type": "integer", "description": "Jumlah hari keterlambatan (>= 0)."},
                    "jumlah_buku": {"type": "integer", "description": "Jumlah buku yang terlambat (>= 1)."},
                },
                "required": ["jumlah_hari_terlambat"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "cek_aturan_peminjaman",
            "description": "Mengecek kuota dan durasi peminjaman buku berdasarkan status keanggotaan.",
            "parameters": {
                "type": "object",
                "properties": {
                    "status_anggota": {"type": "string", "description": "Pilihan: 's1_d3', 'pascasarjana_dosen', atau 'umum'."},
                },
                "required": ["status_anggota"],
            },
        },
    },
]


def _run_groq_chat(
    system_instruction: str,
    augmented_user_prompt: str,
    history: Optional[list[dict[str, str]]],
) -> tuple[str, str, int, int, list[dict[str, Any]]]:
    """Menjalankan agentic tool loop melalui Groq OpenAI-compatible Chat Completions API."""
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    base_messages: list[dict[str, Any]] = [{"role": "system", "content": system_instruction}]
    if isinstance(history, list):
        for msg in history[-6:]:
            if not isinstance(msg, dict):
                continue
            role = "user" if msg.get("role") == "user" else "assistant"
            raw_text = msg.get("text")
            text = raw_text.strip() if isinstance(raw_text, str) else str(raw_text or "").strip()
            if text:
                base_messages.append({"role": role, "content": text})
    base_messages.append({"role": "user", "content": augmented_user_prompt})

    last_exc: Optional[Exception] = None
    for model_name in get_groq_model_candidates():
        messages = [dict(m) for m in base_messages]
        prompt_tokens = 0
        output_tokens = 0
        tools_used: list[dict[str, Any]] = []
        try:
            for _ in range(4):
                resp = httpx.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": model_name,
                        "messages": messages,
                        "tools": _GROQ_TOOL_SCHEMAS,
                        "tool_choice": "auto",
                        "temperature": 0.2,
                        "max_tokens": 1500,
                    },
                    timeout=20.0,
                )
                if resp.status_code >= 400:
                    raise RuntimeError(f"Groq HTTP {resp.status_code}: {resp.text[:160]}")

                data = resp.json()
                usage = data.get("usage") or {}
                prompt_tokens += int(usage.get("prompt_tokens") or 0)
                output_tokens += int(usage.get("completion_tokens") or 0)

                choice = (data.get("choices") or [{}])[0]
                msg_obj = choice.get("message") or {}
                tool_calls = msg_obj.get("tool_calls") or []

                if tool_calls:
                    messages.append({
                        "role": "assistant",
                        "content": msg_obj.get("content") or "",
                        "tool_calls": tool_calls,
                    })
                    for tc in tool_calls:
                        fn_info = tc.get("function") or {}
                        fn_name = fn_info.get("name", "")
                        try:
                            fn_args = json.loads(fn_info.get("arguments") or "{}")
                        except json.JSONDecodeError:
                            fn_args = {}
                        fn = AVAILABLE_TOOLS.get(fn_name)
                        if fn is not None:
                            valid_params = set(inspect.signature(fn).parameters.keys())
                            safe_args = {
                                k: v for k, v in fn_args.items()
                                if k in valid_params and v is not None
                            }
                            result = fn(**safe_args)
                        else:
                            result = {"status": "error", "pesan": f"Tool '{fn_name}' tidak diizinkan (least privilege)."}
                        tools_used.append({"name": fn_name, "args": fn_args, "result": result})
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tc.get("id", ""),
                            "content": json.dumps(result, ensure_ascii=False),
                        })
                    continue

                reply_text = (msg_obj.get("content") or "").strip()
                return reply_text, f"groq/{model_name}", prompt_tokens, output_tokens, tools_used

            return "", f"groq/{model_name}", prompt_tokens, output_tokens, tools_used
        except Exception as exc:
            last_exc = exc
            continue

    if last_exc is not None:
        raise last_exc
    raise RuntimeError("Groq API tidak mengembalikan respons.")


def _is_retryable_model_error(exc: Exception) -> bool:
    """True jika error disebabkan model tidak tersedia/deprecated, rate-limit, atau gangguan sementara."""
    code = getattr(exc, "code", None)
    if code in (404, 429, 503, 504):
        return True
    msg = str(exc).lower()
    return any(
        tok in msg
        for tok in (
            "not_found",
            "no longer available",
            "resource_exhausted",
            "unavailable",
            "deadline_exceeded",
            "timed out",
            "timeout",
        )
    )


def _format_error_detail(exc: Exception) -> str:
    """Menyusun detail teknis singkat tanpa membocorkan rahasia."""
    name = type(exc).__name__
    code = getattr(exc, "code", None)
    status = getattr(exc, "status", None)
    message = getattr(exc, "message", None) or str(exc)
    short_msg = " ".join(str(message).split())
    if len(short_msg) > 160:
        short_msg = short_msg[:157] + "..."
    prefix = " ".join(str(x) for x in (code, status) if x).strip()
    detail = f"{name} ({prefix}: {short_msg})" if prefix else f"{name}: {short_msg}"
    return sanitize_output(detail)


def run_pustaka_agent(
    user_message: str,
    history: Optional[list[dict[str, str]]] = None,
    image_bytes: Optional[bytes] = None,
    image_mime: Optional[str] = None,
    prompt_version: str = ACTIVE_PROMPT_VERSION,
) -> dict[str, Any]:
    """Menjalankan pipeline lengkap PustakaAI untuk satu giliran percakapan."""
    t0 = time.perf_counter()
    active_model = f"groq/{get_groq_model()}" if has_valid_groq_key() else get_gemini_model()

    # 1. Guardrail Keamanan Input (Modul 11)
    sec = inspect_and_sanitize_input(user_message)
    if not sec.is_safe:
        latency_ms = round((time.perf_counter() - t0) * 1000, 1)
        return {
            "reply": f"⚠️ {sec.reason}",
            "blocked": True,
            "intent": "security_blocked",
            "citations": [],
            "tools_used": [],
            "telemetry": {
                "model": active_model,
                "prompt_version": prompt_version,
                "latency_ms": latency_ms,
                "prompt_tokens": 0,
                "output_tokens": 0,
                "cost_idr": 0.0,
                "cost_usd": 0.0,
            },
        }

    # 2. Langkah 1 Chaining: Klasifikasi Intent
    intent = _classify_intent_step(sec.sanitized_text, has_image=bool(image_bytes))

    client = _get_client()

    # 3. Langkah 2 Chaining: RAG Retrieval (Modul 7)
    rag_chunks = rag_engine.retrieve(sec.sanitized_text, top_k=4, client=client)

    # Fallback jika belum ada API key (Groq maupun Gemini) di .env
    if not has_valid_api_key():
        latency_ms = round((time.perf_counter() - t0) * 1000, 1)
        return {
            "reply": (
                "⚠️ **API Key belum diisi di file `.env`.**\n\n"
                "Silakan buka file `.env` di folder proyek, lalu isi `GROQ_API_KEY=...` "
                "(gratis dari console.groq.com) atau `GEMINI_API_KEY=...`, kemudian muat ulang halaman.\n\n"
                f"*(Info diagnostik lokal: Intent terdeteksi `{intent}`, ditemukan {len(rag_chunks)} potongan dokumen RAG yang siap dikirim ke LLM.)*"
            ),
            "blocked": False,
            "intent": intent,
            "citations": [
                {"source": c["source"], "section": c["section"], "score": c["score"]}
                for c in rag_chunks
            ],
            "tools_used": [],
            "telemetry": {
                "model": active_model,
                "prompt_version": prompt_version,
                "latency_ms": latency_ms,
                "prompt_tokens": 0,
                "output_tokens": 0,
                "cost_idr": 0.0,
                "cost_usd": 0.0,
            },
        }

    # 4. Susun Prompt Terstruktur & Riwayat Percakapan (Modul 6)
    system_instruction = PROMPT_VERSIONS.get(prompt_version, PROMPT_VERSIONS[ACTIVE_PROMPT_VERSION])
    wrapped_q = wrap_untrusted_input(sec.sanitized_text)
    augmented_user_prompt = build_rag_prompt(wrapped_q, rag_chunks, intent)

    total_prompt_tokens = 0
    total_output_tokens = 0
    tools_used: list[dict[str, Any]] = []
    final_text = ""
    used_model = active_model

    # 4b. Routing Provider: gunakan Groq terlebih dahulu untuk teks jika GROQ_API_KEY tersedia
    if has_valid_groq_key() and not image_bytes:
        try:
            final_text, used_model, total_prompt_tokens, total_output_tokens, tools_used = _run_groq_chat(
                system_instruction=system_instruction,
                augmented_user_prompt=augmented_user_prompt,
                history=history,
            )
            if final_text:
                LAST_API_STATUS.update({
                    "reachable": True,
                    "model": used_model,
                    "configured_model": active_model,
                    "detail": "",
                })
                final_text = sanitize_output(final_text)
                latency_ms = round((time.perf_counter() - t0) * 1000, 1)
                cost = estimate_cost_idr(total_prompt_tokens, total_output_tokens)
                telemetry = {
                    "model": used_model,
                    "prompt_version": prompt_version,
                    "latency_ms": latency_ms,
                    "prompt_tokens": total_prompt_tokens,
                    "output_tokens": total_output_tokens,
                    "cost_usd": cost["usd"],
                    "cost_idr": cost["idr"],
                }
                METRICS_LOG.append({"intent": intent, **telemetry})
                return {
                    "reply": final_text,
                    "blocked": False,
                    "intent": intent,
                    "citations": [
                        {"source": c["source"], "section": c["section"], "score": c["score"]}
                        for c in rag_chunks
                    ],
                    "tools_used": tools_used,
                    "telemetry": telemetry,
                }
        except Exception as groq_exc:
            if client is None:
                error_detail = _format_error_detail(groq_exc)
                LAST_API_STATUS.update({
                    "reachable": False,
                    "model": used_model,
                    "configured_model": active_model,
                    "detail": error_detail,
                })
                final_text = (
                    "Maaf, terjadi gangguan saat menghubungi layanan Groq API. "
                    "Pastikan `GROQ_API_KEY` valid dan koneksi internet aktif.\n\n"
                    f"Detail teknis singkat: `{error_detail}`"
                )
                final_text = sanitize_output(final_text)
                latency_ms = round((time.perf_counter() - t0) * 1000, 1)
                return {
                    "reply": final_text,
                    "blocked": False,
                    "intent": intent,
                    "citations": [
                        {"source": c["source"], "section": c["section"], "score": c["score"]}
                        for c in rag_chunks
                    ],
                    "tools_used": [],
                    "telemetry": {
                        "model": used_model,
                        "prompt_version": prompt_version,
                        "latency_ms": latency_ms,
                        "prompt_tokens": 0,
                        "output_tokens": 0,
                        "cost_usd": 0.0,
                        "cost_idr": 0.0,
                    },
                }

    contents: list[Any] = []
    if isinstance(history, list):
        for msg in history[-6:]:
            if not isinstance(msg, dict):
                continue
            role = "user" if msg.get("role") == "user" else "model"
            raw_text = msg.get("text")
            text = raw_text.strip() if isinstance(raw_text, str) else str(raw_text or "").strip()
            if text:
                contents.append(types.Content(role=role, parts=[types.Part.from_text(text=text)]))

    user_parts: list[Any] = [types.Part.from_text(text=augmented_user_prompt)]
    if image_bytes and image_mime:
        user_parts.append(types.Part.from_bytes(data=image_bytes, mime_type=image_mime))
    contents.append(types.Content(role="user", parts=user_parts))

    tool_declarations = [
        cari_katalog_buku,
        daftar_katalog_buku,
        hitung_denda_keterlambatan,
        cek_aturan_peminjaman,
    ]

    total_prompt_tokens = 0
    total_output_tokens = 0
    tools_used: list[dict[str, Any]] = []
    final_text = ""
    used_model = active_model

    if client is None:
        latency_ms = round((time.perf_counter() - t0) * 1000, 1)
        return {
            "reply": (
                "Saat ini fitur pembacaan gambar (Multimodal Vision) membutuhkan `GEMINI_API_KEY` aktif, "
                "sedangkan `GROQ_API_KEY` Anda siap melayani seluruh pertanyaan teks, RAG, katalog, dan denda."
            ),
            "blocked": False,
            "intent": intent,
            "citations": [
                {"source": c["source"], "section": c["section"], "score": c["score"]}
                for c in rag_chunks
            ],
            "tools_used": [],
            "telemetry": {
                "model": active_model,
                "prompt_version": prompt_version,
                "latency_ms": latency_ms,
                "prompt_tokens": 0,
                "output_tokens": 0,
                "cost_usd": 0.0,
                "cost_idr": 0.0,
            },
        }

    # 5. Agentic Loop dengan Function Calling + Fallback Model (Modul 6, 8, 13)
    try:
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            tools=tool_declarations,
            temperature=0.2,
            max_output_tokens=1500,
        )

        candidates = get_model_candidates()
        cached_model = LAST_API_STATUS.get("model")
        if (
            LAST_API_STATUS.get("reachable") is True
            and LAST_API_STATUS.get("configured_model") == active_model
            and cached_model in candidates
        ):
            candidates = [cached_model] + [m for m in candidates if m != cached_model]
        last_exc: Optional[Exception] = None

        for idx, candidate_model in enumerate(candidates):
            attempt_contents = list(contents)
            attempt_prompt_tokens = 0
            attempt_output_tokens = 0
            attempt_tools: list[dict[str, Any]] = []
            attempt_text = ""

            try:
                for _ in range(4):
                    response = client.models.generate_content(
                        model=candidate_model,
                        contents=attempt_contents,
                        config=config,
                    )

                    if response.usage_metadata:
                        attempt_prompt_tokens += response.usage_metadata.prompt_token_count or 0
                        attempt_output_tokens += response.usage_metadata.candidates_token_count or 0

                    # Catat pemanggilan fungsi jika AFC mengeksekusinya secara internal
                    afc_hist = getattr(response, "automatic_function_calling_history", None) or []
                    for item in afc_hist:
                        parts = getattr(item, "parts", None) or []
                        for part in parts:
                            fc = getattr(part, "function_call", None)
                            if fc and getattr(fc, "name", None):
                                attempt_tools.append(
                                    {
                                        "name": fc.name,
                                        "args": dict(fc.args) if fc.args else {},
                                    }
                                )

                    # Cek apakah model meminta pemanggilan fungsi manual
                    function_calls = getattr(response, "function_calls", None)
                    if function_calls:
                        if response.candidates and response.candidates[0].content:
                            attempt_contents.append(response.candidates[0].content)

                        tool_response_parts = []
                        for fc in function_calls:
                            fn_name = fc.name
                            fn_args = dict(fc.args) if fc.args else {}
                            fn = AVAILABLE_TOOLS.get(fn_name)
                            if fn is not None:
                                result = fn(**fn_args)
                            else:
                                result = {"status": "error", "pesan": f"Tool '{fn_name}' tidak diizinkan (least privilege)."}

                            attempt_tools.append({"name": fn_name, "args": fn_args, "result": result})
                            tool_response_parts.append(
                                types.Part.from_function_response(
                                    name=fn_name,
                                    response={"result": result},
                                )
                            )
                        attempt_contents.append(types.Content(role="user", parts=tool_response_parts))
                        continue

                    attempt_text = response.text or ""
                    break

                used_model = candidate_model
                total_prompt_tokens = attempt_prompt_tokens
                total_output_tokens = attempt_output_tokens
                tools_used = attempt_tools
                final_text = attempt_text
                LAST_API_STATUS.update({
                    "reachable": True,
                    "model": used_model,
                    "configured_model": active_model,
                    "detail": "",
                })
                last_exc = None
                break
            except Exception as model_exc:
                last_exc = model_exc
                if idx + 1 < len(candidates) and _is_retryable_model_error(model_exc):
                    continue
                raise

        if last_exc is not None:
            raise last_exc

        if not final_text:
            final_text = (
                "Maaf, saya mengalami kendala menyusun jawaban saat ini. "
                "Silakan coba ulangi pertanyaan Anda atau hubungi petugas perpustakaan."
            )

    except Exception as exc:
        # Jalur Fallback yang aman (Modul 6 & 13)
        error_detail = _format_error_detail(exc)
        if image_bytes and has_valid_groq_key():
            final_text = (
                "Maaf, fitur pembacaan gambar (*Multimodal Vision*) sementara belum dapat digunakan "
                "karena kuota layanan Gemini API sedang penuh (`429`).\n\n"
                "Untuk pertanyaan teks (seperti mencari buku *Atomic Habits*, aturan, atau denda), "
                "layanan **Groq** tetap berjalan normal.\n\n"
                f"Detail teknis singkat: `{error_detail}`"
            )
        else:
            LAST_API_STATUS.update({
                "reachable": False,
                "model": used_model,
                "configured_model": active_model,
                "detail": error_detail,
            })
            final_text = (
                "Maaf, terjadi gangguan saat menghubungi layanan Gemini API. "
                "Pastikan `GEMINI_API_KEY` valid dan koneksi internet aktif.\n\n"
                f"Detail teknis singkat: `{error_detail}`"
            )

    final_text = sanitize_output(final_text)
    latency_ms = round((time.perf_counter() - t0) * 1000, 1)
    cost = estimate_cost_idr(total_prompt_tokens, total_output_tokens)

    telemetry = {
        "model": used_model,
        "prompt_version": prompt_version,
        "latency_ms": latency_ms,
        "prompt_tokens": total_prompt_tokens,
        "output_tokens": total_output_tokens,
        "cost_usd": cost["usd"],
        "cost_idr": cost["idr"],
    }
    METRICS_LOG.append({"intent": intent, **telemetry})

    return {
        "reply": final_text,
        "blocked": False,
        "intent": intent,
        "citations": [
            {"source": c["source"], "section": c["section"], "score": c["score"]}
            for c in rag_chunks
        ],
        "tools_used": tools_used,
        "telemetry": telemetry,
    }
