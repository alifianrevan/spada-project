# PustakaAI — Asisten Cerdas Perpustakaan (Capstone Project Modul 14)

**PustakaAI** adalah aplikasi web chatbot Generative AI lokal berbasis **Gemini API** yang dirancang untuk menjawab layanan informasi, aturan tata tertib, pencarian katalog buku, perhitungan denda, serta identifikasi foto sampul buku perpustakaan.

## Pemetaan Teknik & Pilar Modul 3–13
- **Modul 3 (Few-Shot Learning):** Contoh terstruktur pada *system prompt* untuk konsistensi format jawaban dan penolakan di luar cakupan.
- **Modul 4 (Chain-of-Thought):** Instruksi penalaran bertahap sebelum memanggil tool dan menyusun jawaban.
- **Modul 5 (Persona & Constraint):** Peran *Pustakawan Digital* dengan batasan ketat anti-halusinasi.
- **Modul 6 (Template & Prompt Chaining):** Alur `Klasifikasi Intent -> RAG/Tool -> Grounded Response` + jalur *fallback* error.
- **Modul 7 (RAG & Sitasi):** *Chunking* berbasis seksi dokumen (`sop_perpustakaan.md`, `faq_layanan.md`, dan unggahan PDF/MD/TXT) dengan *vector/hybrid retrieval* dan sitasi sumber.
- **Modul 8 (Function Calling / Tool Use):** `cari_katalog_buku`, `hitung_denda_keterlambatan`, `cek_aturan_peminjaman` dengan validasi argumen (*least privilege*).
- **Modul 9 (Multimodal Vision):** Unggah foto sampul buku untuk dikenali judulnya dan dicek stoknya di katalog.
- **Modul 10 (Evaluasi Sistematis):** Skrip `evaluate.py` untuk uji otomatis, uji *A/B testing* (`v1.0` vs `v2.0`), metrik akurasi, latensi, dan token.
- **Modul 11 (Keamanan):** Sanitasi input, deteksi *prompt injection*, pemisahan tag `<pertanyaan_pengguna>`, redaksi rahasia pada output, dan penyimpanan key di `.env`.
- **Modul 12 (Etika & Responsible AI):** Data katalog & contoh teranonimkan, uji *fairness* lintas demografi, dan *disclaimer* transparan di UI.
- **Modul 13 (Biaya & Tata Kelola):** Pelacakan token dan estimasi biaya (IDR/USD) real-time, *caching* query RAG, serta *prompt versioning*.

## Cara Menjalankan di Lokal
1. Pastikan `uv` sudah terpasang, lalu sinkronkan dependensi:
   ```bash
   uv sync
   ```
2. Salin `.env.example` menjadi `.env` (jika belum ada) dan isi `GEMINI_API_KEY` dari Google AI Studio:
   ```env
   GEMINI_API_KEY=AIza...
   ```
3. Jalankan server web lokal:
   ```bash
   uv run uvicorn app.main:app --reload --port 8000
   ```
4. Buka browser ke `http://127.0.0.1:8000`.

## Menjalankan Evaluasi
- Uji deterministik (offline: keamanan, RAG, tool):
  ```bash
  uv run python evaluate.py
  ```
- Uji lengkap *live* A/B testing ke Gemini API (membutuhkan `GEMINI_API_KEY` aktif):
  ```bash
  uv run python evaluate.py --live
  ```
