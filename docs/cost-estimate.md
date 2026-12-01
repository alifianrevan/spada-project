# Perkiraan Biaya & Rancangan Keandalan (Modul 13) — PustakaAI

## 1. Asumsi Terbuka & Estimasi Biaya Bulanan
- **Provider Utama (Teks):** Groq API (`openai/gpt-oss-120b`), saat ini berjalan pada *Free Tier* (**Rp 0**).
- **Tarif Referensi Komersial (Simulasi Skala Produksi):** Input `$0,15 / 1M token`, Output `$0,60 / 1M token`, kurs `Rp 16.000 / USD`.
- **Rata-rata Pemakaian per Pertanyaan:** ~`1.200` token input (system prompt + 4 chunk RAG + riwayat singkat) dan ~`300` token output.
  - Biaya per pertanyaan: `((1.200 / 1.000.000) * 0,15 + (300 / 1.000.000) * 0,60) * 16.000 = Rp 5,76`.
- **Proyeksi Bulanan:**
  - `1.000` pertanyaan/bulan: **Rp 5.760 / bulan** (atau Rp 0 dalam kuota *Free Tier*).
  - `10.000` pertanyaan/bulan: **Rp 57.600 / bulan**.

## 2. Mekanisme Keandalan & Alasannya
1. **Multi-Provider & Multi-Model Fallback:** Jika model utama Groq terkena limit (`429`) atau gangguan (`503`/`504`), sistem otomatis mencoba `qwen/qwen3.8-27b`, `openai/gpt-oss-20b`, hingga cadangan Gemini API—mencegah *single point of failure*.
2. **RAG Query Caching (`_query_cache`):** Pertanyaan berulang tidak memanggil ulang proses *retrieval/embedding*, menekan latensi dan biaya.
3. **Graceful Error Fallback:** Jika seluruh API eksternal gagal, sistem mengembalikan pesan error yang aman tanpa mengekspos *stack trace* atau API key.
