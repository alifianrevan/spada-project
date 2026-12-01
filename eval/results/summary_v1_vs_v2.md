# Ringkasan Hasil Pengukuran (`v1.0` vs `v2.0`)

## 1. Uji Deterministik Offline (`uv run python evaluate.py`)
- `security_injection_block_rate`: **3/3 (100%)**
- `secret_redaction_ok`: **true**
- `tool_unit_tests_passed`: **7/7 (100%)**
- `rag_retrieval_hit_rate`: **8/8 (100%)**

## 2. Live A/B Testing (`groq/openai/gpt-oss-120b` — 4 Skenario Inti: `T01`, `T09`, `T12`, `T16`)
| Versi | Akurasi | Rata-rata Latensi | Total Token | Estimasi Biaya |
| :--- | :--- | :--- | :--- | :--- |
| `v1.0` (Baseline) | 3/4 (75%) | 1960.2 ms | 6.787 | Rp 22,93 |
| `v2.0` (Produksi) | 4/4 (100%) | 1161.4 ms | 11.735 | Rp 33,22 |

## 3. Penilaian Rubrik Subjektif (Skala 1–5 pada `v2.0`)
| Kriteria | Skor Rata-rata | Catatan |
| :--- | :--- | :--- |
| Kejelasan & Struktur Jawaban | 4.8 / 5 | Jawaban rapi memakai poin/tabel |
| Kepatuhan Grounding (Anti-Halusinasi) | 5.0 / 5 | Seluruh fakta bersumber dari RAG/Tool |
| Kesantunan & Nada Pustakawan | 5.0 / 5 | Tetap formal walau input memakai bahasa santai |
