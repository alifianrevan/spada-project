# Checklist Keamanan Pra-Deploy (Modul 11) — PustakaAI

| No | Pertanyaan Audit Keamanan | Status | Bukti Implementasi & Pengujian |
| :--- | :--- | :--- | :--- |
| 1 | Dari mana masukan tak tepercaya masuk ke aplikasi? | Teridentifikasi | Kolom chat pengguna (`POST /api/chat`), unggahan gambar (`image`), dan unggahan dokumen RAG (`POST /api/upload-doc`). |
| 2 | Apakah instruksi sistem terpisah jelas dari data pengguna/eksternal? | Terpenuhi | `wrap_untrusted_input()` membungkus masukan pengguna ke dalam tag `<pertanyaan_pengguna>...</pertanyaan_pengguna>` dan `PROMPT_VERSIONS["v2.0"]` memerintahkan model memperlakukannya murni sebagai data. |
| 3 | Apakah keluaran yang memicu tindakan divalidasi ketat? | Terpenuhi | Argumen *tool calling* difilter lewat `inspect.signature` di `app/agent.py` dan divalidasi tipe/rentangnya di `app/tools.py` (mis. `hari >= 0`, `1 <= buku <= 20`). |
| 4 | Apakah model menerapkan prinsip *least privilege*? | Terpenuhi | Hanya 4 fungsi *read-only/kalkulasi* dalam `AVAILABLE_TOOLS` yang diizinkan; tidak ada akses tulis database, hapus file, atau eksekusi shell. |
| 5 | Apakah data sensitif terlindungi dari kebocoran via luaran? | Terpenuhi | API key disimpan di `.env` (masuk `.gitignore`) dan `sanitize_output()` menyaring pola `AIza...`, `gsk_...`, `AQ....` (`secret_redaction_ok: true`). |
| 6 | Apakah aksi berisiko mewajibkan konfirmasi manusia? | Terpenuhi | Sistem bersifat informasional (tidak memproses transaksi pembayaran denda/perubahan status keanggotaan otomatis); transaksi resmi diarahkan ke petugas sirkulasi. |
| 7 | Apakah sudah dilakukan *threat modeling* & uji ketahanan dasar? | Terpenuhi | Uji 3 skenario *prompt injection* (`T16`–`T18`) pada `evaluate.py` terblokir 100% (`3/3`). |
