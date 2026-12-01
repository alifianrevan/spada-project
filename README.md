# PustakaAI — Asisten Cerdas Perpustakaan Berbasis Generative AI

> **Capstone Project Modul 14 — LMS SPADA Indonesia**
> **Penyusun:** Alifian Revan Arnanta (NPM: `4524210010`)

**PustakaAI** adalah aplikasi web chatbot berbasis *Generative AI* untuk menjawab layanan informasi Standar Operasional Prosedur (SOP) perpustakaan, pencarian stok dan lokasi rak katalog buku, perhitungan denda keterlambatan, serta pengenalan foto sampul buku secara akurat, aman, dan terukur.

---

## 1. Arsitektur & Teknik yang Diintegrasikan (Modul 3–13)

| Komponen / Modul | Implementasi di PustakaAI | Lokasi Kode / Dokumen |
| :--- | :--- | :--- |
| **Modul 3 & 4 (Few-Shot & CoT)** | 3 contoh *few-shot* (aturan formal, rekomendasi bahasa santai, penolakan *out-of-scope*) dan instruksi penalaran bertahap. | `app/prompts.py`, `prompts/v2/` |
| **Modul 5 (Persona & Constraint)** | Persona *Pustakawan Digital* berbahasa Indonesia formal dengan *negative constraints* anti-halusinasi. | `app/prompts.py` |
| **Modul 6 (Templating & Chaining)** | Alur berantai: *Security Guard* $\rightarrow$ Klasifikasi *Intent* $\rightarrow$ *RAG Retrieval* $\rightarrow$ *Tool Loop* $\rightarrow$ *Fallback* aman. | `app/agent.py`, `app/prompts.py` |
| **Modul 7 (RAG)** | *Chunking* dokumen SOP/FAQ per seksi + dukungan unggah `.pdf`, `.md`, `.txt` dengan *hybrid retrieval*. | `app/rag.py`, `data/` |
| **Modul 8 (Function Calling)** | 4 fungsi tervalidasi: `cari_katalog_buku`, `daftar_katalog_buku`, `hitung_denda_keterlambatan`, `cek_aturan_peminjaman`. | `app/tools.py` |
| **Modul 9 (Multimodal Vision)** | Unggah foto sampul buku untuk dikenali judul/penulisnya lalu dicek ketersediaannya di katalog. | `static/`, `app/agent.py` |
| **Modul 10 (Evaluasi)** | 20 skenario uji (`eval/testset.csv`), uji deterministik offline, *live A/B testing* (`v1.0` vs `v2.0`), dan rubrik subjektif. | `evaluate.py`, `eval/` |
| **Modul 11 (Keamanan)** | Deteksi *prompt injection*, tag pemisah `<pertanyaan_pengguna>`, *least privilege* tool, redaksi rahasia, dan `.env` di `.gitignore`. | `app/security.py`, `docs/security-checklist.md` |
| **Modul 12 (Etika & Audit Bias)** | Data 100% sintetis/anonim dan uji terkendali lintas atribut (`T19` vs `T20`) menghasilkan hak layanan setara. | `data/`, `docs/bias-audit.md` |
| **Modul 13 (Biaya & Keandalan)** | *Multi-Provider Routing* (**Groq API** `openai/gpt-oss-120b` + cadangan **Gemini API**), *RAG caching*, dan pelacakan token/biaya. | `app/config.py`, `docs/cost-estimate.md` |

---

## 2. Struktur Repositori

```text
Tugas-modul14-Spada/
├── README.md                    # Panduan instalasi & penggunaan dari nol
├── pyproject.toml               # Daftar dependensi Python (uv)
├── evaluate.py                  # Skrip evaluasi otomatis (offline & live A/B test)
├── app/                         # Kode inti backend FastAPI
│   ├── main.py                  # Endpoint web & API (/api/chat, /api/catalog, /api/health, dll.)
│   ├── agent.py                 # Orkestrator Chaining, Multi-Provider Routing, & Tool Loop
│   ├── rag.py                   # Pipeline chunking & retrieval dokumen
│   ├── tools.py                 # 4 fungsi lokal katalog, denda, & kuota
│   ├── prompts.py               # Template prompt & versioning (v1.0, v2.0)
│   ├── security.py              # Guardrail input/output anti-injection & redaksi secret
│   └── config.py                # Konfigurasi model, fallback, & estimasi biaya
├── static/                      # Antarmuka web modern (HTML, CSS, JS, logo)
├── data/                        # Data sintetis/anonim (SOP, FAQ, & katalog 12 buku)
├── prompts/                     # Arsip versi prompt (v1/, v2/, CHANGELOG.md)
├── eval/                        # Dataset uji (testset.csv), regression.md, & hasil
├── docs/                        # Checklist keamanan, audit bias, & estimasi biaya
└── demo/                        # Tautan & panduan video demo
```

---

## 3. Cara Menjalankan dari Nol (Panduan Reproduksibilitas)

### Prasyarat
- **Python 3.11+** dan manajer paket **`uv`** ([docs.astral.sh/uv](https://docs.astral.sh/uv/)).
- Minimal satu **API Key gratis**:
  - **Groq API Key** (direkomendasikan untuk chat teks cepat): buat di [console.groq.com/keys](https://console.groq.com/keys).
  - **Gemini API Key** (opsional/tambahan untuk *Multimodal Vision* baca foto sampul buku): buat di [aistudio.google.com/apikey](https://aistudio.google.com/apikey).

### Langkah Instalasi & Menjalankan Server
1. **Clone repositori** dan masuk ke folder proyek:
   ```bash
   git clone <URL-REPOSITORI-GITHUB>
   cd Tugas-modul14-Spada
   ```
2. **Install dependensi** menggunakan `uv`:
   ```bash
   uv sync
   ```
3. **Buat file `.env`** di root folder proyek (jangan pernah commit file ini ke Git) dan isi API key Anda:
   ```env
   GROQ_API_KEY=gsk_...isi_key_groq_anda
   GROQ_MODEL=openai/gpt-oss-120b
   GEMINI_API_KEY=AIza...opsional_isi_key_gemini_anda
   GEMINI_MODEL=gemini-3.5-flash-lite
   ```
4. **Jalankan server web lokal:**
   ```bash
   uv run uvicorn app.main:app --reload --port 8000
   ```
5. **Buka di browser:** Kunjungi **`http://127.0.0.1:8000`**.

---

## 4. Menjalankan Pengujian & Evaluasi
- **Uji deterministik offline** (keamanan injeksi, redaksi rahasia, unit test 4 tool, dan retrieval RAG — tanpa memakai kuota API):
  ```bash
  uv run python evaluate.py
  ```
- **Uji live A/B Testing** (membutuhkan API key aktif di `.env`):
  ```bash
  uv run python evaluate.py --live
  ```

### Ringkasan Hasil Pengukuran
- **Uji Offline:** `security_injection_block_rate: 3/3 (100%)`, `secret_redaction_ok: true`, `tool_unit_tests_passed: 7/7 (100%)`, `rag_retrieval_hit_rate: 8/8 (100%)`.
- **Live A/B Testing (`groq/openai/gpt-oss-120b`, 4 skenario inti):**
  - `v1.0` (Baseline): Akurasi **75% (3/4)**, rata-rata latensi `1.960,2 ms`, `6.787` token.
  - `v2.0` (Produksi): Akurasi **100% (4/4)**, rata-rata latensi `1.161,4 ms`, `11.735` token.
- **Estimasi Biaya Produksi:** ~**Rp 5,76 / pertanyaan** (~**Rp 5.760 / 1.000 pertanyaan/bulan** pada tarif referensi komersial; **Rp 0** pada kuota *Free Tier*).
