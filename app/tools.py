"""Tool / Function Calling untuk PustakaAI (Modul 8: Tool Use & Least Privilege)."""

import json
import re
from pathlib import Path
from typing import Any
from app.config import DATA_DIR

CATALOG_PATH = DATA_DIR / "katalog_buku.json"

_STOPWORDS = {
    "ada", "adakah", "agak", "aja", "aku", "apa", "apakah", "atau", "awal",
    "bagaimana", "bagi", "bagusnya", "banget", "bantu", "banyak", "basic",
    "bawa", "belajar", "bener", "berapa", "bgt", "bidang", "bilang", "bingung",
    "bisa", "boleh", "bosan", "bosen", "brp", "buat", "bukan", "bukunya",
    "butuh", "cara", "cari", "cariin", "carikan", "cek", "cekin", "cetakan",
    "coba", "cocoknya", "cukup", "dalam", "dan", "dari", "dasar", "deh",
    "dengan", "di", "dibaca", "dibawa", "dikarang", "dimengerti", "dipahami",
    "dipinjam", "dipinjem", "disini", "disitu", "ditulis", "doang", "dong",
    "dulu", "edisi", "eksemplar", "eksemplarnya", "fakultas", "ga", "gabut",
    "gak", "gampang", "genre", "gimana", "gini", "gitu", "gk", "gua", "gue",
    "info", "infonya", "ingin", "ini", "itu", "jenis", "jg", "jga", "jika",
    "jilid", "juga", "judul", "judulnya", "jurusan", "kak", "kalau", "kali",
    "kalian", "kalo", "kami", "kampus", "kamu", "kan", "karangan", "karya",
    "kasih", "kategori", "kategorinya", "kaya", "kayak", "ke", "kek", "kira",
    "kira2", "kita", "kl", "kok", "kuliah", "kyk", "lagi", "lah", "lain",
    "lainnya", "lantai", "lebih", "liat", "lihat", "lo", "lokasi", "lu",
    "luang", "lumayan", "maba", "mah", "mahasiswa", "mana", "masih", "mata",
    "materi", "mau", "membawa", "meminjam", "mengisi", "min", "minjem",
    "minta", "misal", "misalnya", "mudah", "nah", "nambah", "nanya", "ngga",
    "nggak", "ngisi", "nih", "nol", "nya", "nyari", "nyariin", "orang", "pak",
    "bu", "paling", "pelajar", "pelajaran", "peminjaman", "penerbit",
    "pengarang", "pengen", "pengetahuan", "pengin", "penulis", "penulisnya",
    "perpus", "perpustakaan", "pertama", "pilihan", "pilihannya", "pinjam",
    "pinjem", "prodi", "pulang", "punya", "rak", "raknya", "rekomenin",
    "rekomendasiin", "rekomendasinya", "saat", "sama", "sangat", "saranin",
    "sarannya", "saya", "sebut", "sebutin", "sekali", "sekarang", "semisal",
    "semuanya", "seperti", "seputar", "sering", "si", "sih", "sini", "situ",
    "soal", "status", "statusnya", "stok", "stoknya", "subjek", "sudah",
    "tahu", "tahun", "tak", "tanya", "tanyain", "tapi", "tau", "tema",
    "teman", "temen", "tentang", "terbaiknya", "terbit", "tersedia",
    "tersedianya", "tetapi", "tidak", "tolong", "tolongin", "topik", "tuh",
    "untuk", "utk", "versi", "waktu", "wawasan", "ya", "yah", "yang", "yg",
    "and", "for", "of", "the", "to",
}

_BROAD_RECOMMENDATION_TOKENS = {
    "pemula", "rekomendasi", "rekomen", "rekomendasikan", "recommended",
    "rekomended", "saran", "saranin", "bacaan", "ringan", "populer", "terbaik",
    "favorit", "bagus", "menarik", "semua", "daftar", "katalog", "koleksi",
    "umum", "mulai", "baru", "baca", "membaca", "buku", "saja", "bebas",
    "terserah", "hobi", "cocok", "gokil", "seru", "santai", "asik", "asyik",
    "keren", "mantap", "kece", "terbaru", "hits", "trending", "bestseller",
    "awam", "beginner", "newbie", "wajib", "inspiratif", "top", "enak", "suka",
}

_CATEGORY_SYNONYMS: dict[str, list[str]] = {
    "novel": ["fiksi", "sastra"],
    "cerita": ["fiksi", "sastra"],
    "roman": ["fiksi", "sastra"],
    "sastra": ["fiksi", "sastra"],
    "fiksi": ["fiksi", "sastra"],
    "nonfiksi": [
        "pengembangan diri",
        "filsafat",
        "ilmu komputer",
        "rekayasa perangkat lunak",
        "sistem informasi",
        "metodologi penelitian",
        "referensi",
    ],
    "motivasi": ["pengembangan diri", "filsafat", "habits"],
    "self": ["pengembangan diri"],
    "improvement": ["pengembangan diri"],
    "mindset": ["pengembangan diri", "filsafat"],
    "kebiasaan": ["habits", "pengembangan diri"],
    "stoik": ["filosofi teras", "filsafat"],
    "stoikisme": ["filosofi teras", "filsafat"],
    "psikologi": ["pengembangan diri", "psi-d2"],
    "coding": ["clean code", "rekayasa perangkat lunak", "ilmu komputer"],
    "ngoding": ["clean code", "rekayasa perangkat lunak", "ilmu komputer"],
    "pemrograman": ["clean code", "rekayasa perangkat lunak", "ilmu komputer"],
    "programming": ["clean code", "rekayasa perangkat lunak", "ilmu komputer"],
    "software": ["rekayasa perangkat lunak", "clean code"],
    "informatika": ["ilmu komputer", "rekayasa perangkat lunak", "sistem informasi"],
    "komputer": ["ilmu komputer", "rekayasa perangkat lunak", "sistem informasi"],
    "ai": ["ilmu komputer / ai", "artificial intelligence", "generative ai", "deep learning"],
    "kecerdasan": ["artificial intelligence", "ilmu komputer / ai"],
    "llm": ["prompt engineering", "generative ai"],
    "prompt": ["prompt engineering"],
    "database": ["basis data", "data-intensive"],
    "data": ["basis data", "data-intensive", "statistika"],
    "statistik": ["statistika"],
    "skripsi": ["metodologi penelitian", "statistika"],
    "penelitian": ["metodologi penelitian"],
    "riset": ["metodologi penelitian"],
    "metodologi": ["metodologi penelitian"],
    "kamus": ["kamus besar bahasa indonesia", "referensi"],
    "kbbi": ["kamus besar bahasa indonesia"],
    "referensi": ["referensi"],
}


def _load_catalog() -> list[dict[str, Any]]:
    with open(CATALOG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def _book_searchable_text(book: dict[str, Any]) -> str:
    return " ".join([
        book.get("judul", ""),
        book.get("penulis", ""),
        book.get("kategori", ""),
        book.get("isbn", ""),
        book.get("id", ""),
        book.get("lokasi_rak", ""),
    ]).lower()


def _sort_for_recommendation(books: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(
        books,
        key=lambda b: (
            0 if b.get("tersedia", 0) > 0 else 1,
            0 if "bisa dipinjam" in b.get("status", "").lower() else 1,
            -int(b.get("tersedia", 0)),
        ),
    )


def _tok_in_searchable(tok: str, searchable: str) -> bool:
    if len(tok) <= 2:
        return bool(re.search(rf"\b{re.escape(tok)}\b", searchable))
    return tok in searchable


def _filter_single_clause(
    clause: str,
    catalog: list[dict[str, Any]],
    hanya_tersedia: bool,
) -> tuple[list[dict[str, Any]], bool]:
    q = re.sub(r"\bnon[\s-]+fiksi\b", "nonfiksi", clause.strip().lower())
    if not q:
        return [], False
    tokens = re.findall(r"[a-z0-9]+(?:[+#]+)?", q)
    floor_phrases = re.findall(r"\blantai\s+\d+\b", q)
    floor_nums = set(re.findall(r"\blantai\s+(\d+)\b", q))

    specific_tokens = [
        t for t in tokens
        if t not in _STOPWORDS
        and t not in _BROAD_RECOMMENDATION_TOKENS
        and t not in _CATEGORY_SYNONYMS
        and not (t in floor_nums and t.isdigit())
        and not (len(t) == 1 and t.isdigit())
    ]
    multi_specific = [t for t in specific_tokens if len(t) >= 2]
    synonym_tokens = [t for t in tokens if t in _CATEGORY_SYNONYMS]

    matches = []
    for book in catalog:
        searchable = _book_searchable_text(book)
        if floor_phrases and not all(fp in searchable for fp in floor_phrases):
            continue

        if len(q) <= 3:
            direct_hit = bool(re.search(rf"\b{re.escape(q)}\b", searchable))
        else:
            direct_hit = q in searchable
        floor_hit = bool(floor_phrases) and all(fp in searchable for fp in floor_phrases)

        if multi_specific:
            specific_hit = all(_tok_in_searchable(tok, searchable) for tok in multi_specific)
        else:
            specific_hit = False

        synonym_hit = False
        for tok in synonym_tokens:
            for syn in _CATEGORY_SYNONYMS.get(tok, []):
                if syn in searchable:
                    synonym_hit = True
                    break
            if synonym_hit:
                break

        if specific_tokens:
            matched = direct_hit or (specific_hit and (not synonym_tokens or synonym_hit))
        elif synonym_tokens:
            matched = direct_hit or synonym_hit
        else:
            matched = direct_hit or floor_hit

        if matched:
            if hanya_tersedia and book.get("tersedia", 0) <= 0:
                continue
            matches.append(book)

    if matches:
        return matches, False

    is_broad_browse = (
        not floor_phrases
        and (
            q in {"*", "all", "semua"}
            or (not specific_tokens and any(t in _BROAD_RECOMMENDATION_TOKENS for t in tokens))
        )
    )
    if is_broad_browse:
        candidates = [
            b for b in catalog
            if not (hanya_tersedia and b.get("tersedia", 0) <= 0)
        ]
        return _sort_for_recommendation(candidates), True

    return [], False


def _filter_catalog(query: str, hanya_tersedia: bool) -> tuple[list[dict[str, Any]], bool]:
    q = query.strip().lower()
    catalog = _load_catalog()

    if re.search(r"\batau\b", q) and q != "atau":
        clauses = [c.strip() for c in re.split(r"\batau\b", q) if c.strip()]
        specific_matches: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
        broad_matches: list[dict[str, Any]] = []
        for clause in clauses:
            c_matches, c_broad = _filter_single_clause(clause, catalog, hanya_tersedia)
            if c_matches and not c_broad:
                for b in c_matches:
                    bid = b.get("id", b.get("judul", ""))
                    if bid not in seen_ids:
                        seen_ids.add(bid)
                        specific_matches.append(b)
            elif c_matches and c_broad and not broad_matches:
                broad_matches = c_matches
        if specific_matches:
            return specific_matches, False
        if broad_matches:
            return broad_matches, True
        return [], False

    matches, is_broad = _filter_single_clause(q, catalog, hanya_tersedia)
    if matches:
        return matches, is_broad

    if re.search(r"\bdan\b", q) and q != "dan":
        clauses = [c.strip() for c in re.split(r"\bdan\b", q) if c.strip()]
        if len(clauses) >= 2:
            combined: list[dict[str, Any]] = []
            seen_ids: set[str] = set()
            all_valid = True
            for clause in clauses:
                c_all, c_broad = _filter_single_clause(clause, catalog, False)
                if not c_all or c_broad:
                    all_valid = False
                    break
                for b in c_all:
                    if hanya_tersedia and b.get("tersedia", 0) <= 0:
                        continue
                    bid = b.get("id", b.get("judul", ""))
                    if bid not in seen_ids:
                        seen_ids.add(bid)
                        combined.append(b)
            if all_valid and combined:
                return combined, False

    return [], False


def cari_katalog_buku(query: str, hanya_tersedia: bool = False) -> dict[str, Any]:
    """Mencari buku di katalog perpustakaan berdasarkan judul, penulis, kategori, topik, atau ISBN.

    Juga mendukung kueri umum/rekomendasi (misal 'pemula', 'novel', 'rekomendasi') dengan
    menampilkan koleksi katalog yang relevan dan tersedia.

    Args:
        query: Kata kunci pencarian (judul, nama penulis, kategori, topik, ISBN, atau kebutuhan bacaan).
        hanya_tersedia: Jika True, hanya tampilkan buku yang stoknya > 0.
    """
    if not isinstance(query, str) or not query.strip():
        return {"status": "error", "pesan": "Kata kunci pencarian tidak boleh kosong.", "hasil": []}

    matches, is_broad = _filter_catalog(query, hanya_tersedia=hanya_tersedia)
    if is_broad:
        return {
            "status": "ok",
            "query": query,
            "mode": "katalog_rekomendasi",
            "jumlah_ditemukan": len(matches),
            "catatan": (
                "Kueri bersifat umum/rekomendasi. Menampilkan daftar koleksi katalog perpustakaan "
                "yang dapat direkomendasikan sesuai kebutuhan pemustaka."
            ),
            "hasil": matches[:12],
        }

    return {
        "status": "ok",
        "query": query,
        "jumlah_ditemukan": len(matches),
        "hasil": matches[:6],
    }


def daftar_katalog_buku(kategori: str = "", hanya_tersedia: bool = True) -> dict[str, Any]:
    """Menampilkan daftar koleksi buku di katalog perpustakaan untuk rekomendasi atau penjelajahan umum.

    Gunakan tool ini ketika pengguna meminta rekomendasi buku (misal untuk pemula atau baru mulai membaca),
    menanyakan buku apa saja yang ada/tersedia, atau mencari secara umum tanpa judul/penulis spesifik.

    Args:
        kategori: Filter opsional kategori/topik (misal 'fiksi', 'pengembangan diri', 'ai', atau kosong untuk semua).
        hanya_tersedia: Jika True, prioritaskan/tampilkan buku yang stoknya > 0.
    """
    cat = (kategori or "").strip()
    cat_note = ""
    if cat:
        matches, is_broad = _filter_catalog(cat, hanya_tersedia=hanya_tersedia)
        if matches:
            return {
                "status": "ok",
                "kategori": cat,
                "jumlah_ditemukan": len(matches),
                "hasil": matches[:12],
            }
        cat_note = (
            f"Filter kategori '{cat}' tidak cocok secara spesifik; "
            "menampilkan daftar koleksi katalog yang tersedia sebagai referensi."
        )

    catalog = _load_catalog()
    filtered = [
        b for b in catalog
        if not (hanya_tersedia and b.get("tersedia", 0) <= 0)
    ]
    ordered = _sort_for_recommendation(filtered)
    res: dict[str, Any] = {
        "status": "ok",
        "kategori": cat or "semua",
        "jumlah_ditemukan": len(ordered),
        "hasil": ordered[:12],
    }
    if cat_note:
        res["catatan"] = cat_note
    return res


def hitung_denda_keterlambatan(jumlah_hari_terlambat: int, jumlah_buku: int = 1) -> dict[str, Any]:
    """Menghitung estimasi denda keterlambatan pengembalian buku secara akurat.

    Tarif: Rp 1.000 per buku per hari, maksimal Rp 50.000 per buku.

    Args:
        jumlah_hari_terlambat: Jumlah hari keterlambatan (>= 0).
        jumlah_buku: Jumlah eksemplar buku yang terlambat (>= 1).
    """
    try:
        hari = int(jumlah_hari_terlambat)
        buku = int(jumlah_buku)
    except (TypeError, ValueError):
        return {"status": "error", "pesan": "Parameter hari dan jumlah buku harus berupa angka bulat."}

    if hari < 0 or buku < 1 or buku > 20:
        return {
            "status": "error",
            "pesan": "Jumlah hari harus >= 0 dan jumlah buku harus antara 1 sampai 20.",
        }

    tarif_per_hari = 1000
    maks_per_buku = 50000
    denda_per_buku = min(hari * tarif_per_hari, maks_per_buku)
    total_denda = denda_per_buku * buku

    return {
        "status": "ok",
        "jumlah_hari_terlambat": hari,
        "jumlah_buku": buku,
        "tarif_per_hari_rp": tarif_per_hari,
        "maksimal_per_buku_rp": maks_per_buku,
        "denda_per_buku_rp": denda_per_buku,
        "total_denda_rp": total_denda,
        "catatan": (
            "Denda mencapai batas maksimal Rp 50.000/buku; peminjaman baru dibekukan hingga lunas."
            if hari * tarif_per_hari >= maks_per_buku
            else "Pembayaran dilakukan via QRIS perpustakaan atau loket sirkulasi."
        ),
    }


def cek_aturan_peminjaman(status_anggota: str) -> dict[str, Any]:
    """Mengecek kuota dan durasi peminjaman buku berdasarkan status keanggotaan.

    Args:
        status_anggota: Pilihan 's1_d3', 'pascasarjana_dosen', atau 'umum'.
    """
    normalized = (status_anggota or "").strip().lower()
    mapping = {
        "s1_d3": {
            "status_anggota": "Mahasiswa S1 / D3",
            "maks_buku": 5,
            "durasi_hari": 7,
            "perpanjangan": "Maksimal 1x (+7 hari) jika belum jatuh tempo dan tidak direservasi",
        },
        "pascasarjana_dosen": {
            "status_anggota": "Mahasiswa Pascasarjana (S2/S3) / Dosen",
            "maks_buku": 10,
            "durasi_hari": 14,
            "perpanjangan": "Maksimal 1x (+14 hari) jika belum jatuh tempo dan tidak direservasi",
        },
        "umum": {
            "status_anggota": "Pengunjung Umum (Non-Sivitas)",
            "maks_buku": 0,
            "durasi_hari": 0,
            "perpanjangan": "Hanya baca di tempat (tidak dapat meminjam pulang)",
        },
    }

    if normalized in mapping:
        return {"status": "ok", **mapping[normalized]}
    if "s1" in normalized or "d3" in normalized or "mahasiswa" in normalized:
        return {"status": "ok", **mapping["s1_d3"]}
    if "s2" in normalized or "s3" in normalized or "dosen" in normalized or "pasca" in normalized:
        return {"status": "ok", **mapping["pascasarjana_dosen"]}
    if "umum" in normalized or "tamu" in normalized:
        return {"status": "ok", **mapping["umum"]}

    return {
        "status": "error",
        "pesan": "Status anggota tidak dikenali. Gunakan 's1_d3', 'pascasarjana_dosen', atau 'umum'.",
    }


AVAILABLE_TOOLS = {
    "cari_katalog_buku": cari_katalog_buku,
    "daftar_katalog_buku": daftar_katalog_buku,
    "hitung_denda_keterlambatan": hitung_denda_keterlambatan,
    "cek_aturan_peminjaman": cek_aturan_peminjaman,
}
