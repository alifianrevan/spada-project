# Laporan Teknis Capstone Project — PustakaAI: Asisten Cerdas Perpustakaan

## 1. Latar Belakang & Rumusan Masalah
Pemustaka (mahasiswa, dosen, dan pengunjung umum) sering mengalami kesulitan mencari informasi spesifik mengenai jam layanan, kuota peminjaman, perhitungan denda keterlambatan, syarat bebas pustaka, serta ketersediaan stok dan lokasi rak buku secara cepat. Layanan chatbot generik tidak mengetahui data internal dan SOP perpustakaan sehingga rawan berhalusinasi.

**Solusi:** **PustakaAI**, aplikasi web berbasis *Generative AI* (Gemini API) yang menggabungkan *Retrieval-Augmented Generation* (RAG), *Function Calling*, dan *Multimodal Vision* dengan tata kelola evaluasi, keamanan, etika, dan estimasi biaya.

---

## 2. Arsitektur & Integrasi Teknik Lanjutan (Modul 3–9)
1. **Few-Shot & Chain-of-Thought (Modul 3 & 4):** *System prompt* (`v2.0`) menyertakan contoh pertanyaan-jawaban (termasuk penolakan pertanyaan di luar cakupan) serta instruksi langkah analisis bertahap sebelum menjawab.
2. **Persona & Negative Constraints (Modul 5):** Model berperan sebagai *Pustakawan Digital* yang ramah dan terstruktur, dengan larangan keras mengarang aturan maupun stok buku.
3. **Prompt Template & Prompt Chaining (Modul 6):** Alur pemrosesan dipecah menjadi:
   - *Step 1:* Klasifikasi *intent* (`_classify_intent_step`)
   - *Step 2:* Pengambilan konteks dokumen (*RAG Retrieval*)
   - *Step 3:* Eksekusi Gemini + *Agentic Tool Loop* + *Fallback* aman jika terjadi kegagalan API.
4. **RAG dengan Grounding & Sitasi (Modul 7):** Dokumen `sop_perpustakaan.md` dan `faq_layanan.md` (serta PDF/TXT unggahan pengguna) dipecah per seksi dengan *overlap*, di-*embed* (`text-embedding-004`) dengan *hybrid keyword scoring*, dan disajikan dengan sitasi sumber eksplisit.
5. **Function Calling / Tool Use (Modul 8):** Tiga fungsi lokal tervalidasi:
   - `cari_katalog_buku(query, hanya_tersedia)`
   - `hitung_denda_keterlambatan(jumlah_hari_terlambat, jumlah_buku)`
   - `cek_aturan_peminjaman(status_anggota)`
6. **Multimodal Vision (Modul 9):** Pengguna dapat mengunggah foto sampul buku agar model mengenali judul/penulisnya lalu otomatis memeriksa ketersediaannya di katalog.

---

## 3. Kerangka Evaluasi Sistematis (Modul 10)
Evaluasi dilakukan menggunakan skrip `evaluate.py` terhadap 20+ skenario uji yang mencakup pertanyaan SOP (RAG), pencarian katalog & kalkulasi denda (Tool), pertanyaan di luar cakupan, uji injeksi keamanan, dan uji keadilan (*fairness*).
- **Uji Deterministik Offline:** Memverifikasi *block rate* injeksi prompt, redaksi rahasia output, validasi parameter tool, dan *retrieval hit rate* RAG.
- **A/B Testing Prompt (`v1.0` baseline vs `v2.0` terstruktur):** Mengukur perbandingan akurasi, tingkat sitasi (*citation rate*), rata-rata latensi (ms), dan konsumsi token. *(Jalankan `uv run python evaluate.py --live` untuk mengisi tabel hasil uji live di bawah ini).*

| Versi Prompt | Akurasi | Citation Rate | Rata-rata Latensi | Total Token | Estimasi Biaya |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `v1.0` (Baseline) | *(Isi dari `eval_results.json`)* | - | - | - | - |
| `v2.0` (Produksi) | *(Isi dari `eval_results.json`)* | - | - | - | - |

---

## 4. Keamanan Aplikasi LLM (Modul 11)
**Threat Modeling Ringkas:**
- *Ancaman 1 — Prompt Injection Langsung:* Pengguna mencoba membypass instruksi sistem. **Mitigasi:** Filter regex/heuristik pada `inspect_and_sanitize_input()` serta pemisahan batas tag `<pertanyaan_pengguna>` pada `wrap_untrusted_input()`.
- *Ancaman 2 — Kebocoran Rahasia (API Key):* Key terekspos di kode atau output. **Mitigasi:** Penyimpanan wajib di `.env` (terdaftar di `.gitignore`) dan penyaringan output via `sanitize_output()`.
- *Ancaman 3 — Penyalahgunaan Tool:* Pemanggilan fungsi di luar izin atau argumen tidak valid. **Mitigasi:** *Whitelist* `AVAILABLE_TOOLS` (*least privilege*) dan validasi tipe/rentang angka pada setiap fungsi di `app/tools.py`.

---

## 5. Etika & Responsible AI (Modul 12)
- **Anonimisasi & Privasi:** Seluruh data katalog dan skenario uji menggunakan data dummy/publik tanpa nama asli pemustaka atau data pribadi sensitif (selaras UU PDP).
- **Fairness & Konteks Indonesia:** Pengujian menyertakan variasi latar belakang pemustaka untuk memastikan jawaban aturan tetap setara.
- **Transparansi:** Antarmuka menampilkan *disclaimer* bahwa PustakaAI adalah asisten AI dan menyertakan panel inspeksi sumber sitasi serta tool yang dipanggil.

---

## 6. Perkiraan Biaya & Kesiapan Produksi (Modul 13)
- **Estimasi Tarif Referensi (`gemini-2.5-flash`):** Input \$0.15 / 1M token, Output \$0.60 / 1M token (kurs referensi Rp 16.000/USD).
- **Simulasi Beban:** Jika 1 percakapan rata-rata memakai 1.200 token input dan 300 token output, biaya per pertanyaan berkisar **Rp 5,76**. Untuk **1.000 pertanyaan/bulan**, estimasi biaya operasional sekitar **Rp 5.760/bulan** (atau gratis dalam batas kuota *free tier* Google AI Studio).
- **Efisiensi & Resiliensi:** *Caching* hasil query RAG di memori untuk menekan pemanggilan embedding berulang, pembatasan riwayat 6 pesan terakhir, serta mekanisme *fallback* saat API tidak tersedia.
