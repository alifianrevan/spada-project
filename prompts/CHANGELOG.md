# Prompt Changelog — PustakaAI

## v2.0 (Produksi)
**Perubahan:**
- Menambahkan *Persona* Pustakawan Digital & *Negative Constraints* anti-halusinasi (Modul 5).
- Menambahkan 3 *Few-Shot Examples* (aturan S1, rekomendasi bahasa santai, penolakan *out-of-scope*) (Modul 3).
- Menambahkan instruksi penalaran bertahap (*Chain-of-Thought*) dan aturan pemanggilan *tool* eksplisit (Modul 4 & 8).
- Menambahkan pemisah `<pertanyaan_pengguna>` untuk mitigasi *prompt injection* (Modul 11).
- Menghilangkan tag sitasi mentah `[Sumber: ...]` di tampilan pengguna agar respons lebih alami tanpa mengurangi *grounding* RAG di backend.

**Alasan:**
Pada `v1.0` baseline, model terkadang menjawab terlalu umum, tidak memanggil `daftar_katalog_buku` pada kueri santai, dan rawan menebak angka denda tanpa memanggil tool. Pengujian *A/B test* menunjukkan peningkatan akurasi dari `75%` (`v1.0`) menjadi `100%` (`v2.0`).

## v1.0 (Baseline)
- System prompt generik 2 kalimat tanpa persona, tanpa contoh *few-shot*, dan tanpa aturan pemanggilan tool eksplisit.
