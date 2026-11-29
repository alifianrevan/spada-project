"""Pipeline RAG lokal dengan chunking berbasis seksi, caching, dan sitasi (Modul 7 & 13)."""

import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional
import numpy as np
from pypdf import PdfReader

from app.config import DATA_DIR, get_embedding_candidates, has_valid_api_key


@dataclass
class DocumentChunk:
    chunk_id: str
    source: str
    section: str
    text: str
    embedding: Optional[list[float]] = None


class LibraryRAG:
    """Vector store & retriever lokal untuk dokumen perpustakaan."""

    def __init__(self) -> None:
        self.chunks: list[DocumentChunk] = []
        self._query_cache: dict[str, list[dict]] = {}
        self._working_embedding_model: Optional[str] = None
        self.load_default_documents()

    def load_default_documents(self) -> None:
        self.chunks = []
        self._query_cache.clear()
        for md_file in sorted(DATA_DIR.glob("*.md")):
            text = md_file.read_text(encoding="utf-8")
            self.add_document(md_file.name, text)

    def add_document(self, filename: str, content: str) -> int:
        """Memecah dokumen menjadi chunk per seksi dengan overlap (Modul 7)."""
        sections = re.split(r"(?m)^(#{1,3}\s+.+)$", content)
        current_section = "Umum"
        added = 0

        buffer_parts: list[tuple[str, str]] = []
        for part in sections:
            part = part.strip()
            if not part:
                continue
            if re.match(r"^#{1,3}\s+", part):
                current_section = part.lstrip("#").strip()
            else:
                buffer_parts.append((current_section, part))

        if not buffer_parts and content.strip():
            buffer_parts.append(("Umum", content.strip()))

        for sec, body in buffer_parts:
            sub_chunks = self._split_with_overlap(body, max_chars=550, overlap=80)
            for idx, sub in enumerate(sub_chunks, start=1):
                cid = f"{filename}#{len(self.chunks) + 1}"
                self.chunks.append(
                    DocumentChunk(
                        chunk_id=cid,
                        source=filename,
                        section=sec,
                        text=sub,
                    )
                )
                added += 1

        self._query_cache.clear()
        return added

    def add_pdf_bytes(self, filename: str, pdf_bytes: bytes) -> int:
        """Mengekstrak teks dari PDF yang diunggah user dan menambahkannya ke RAG."""
        import io
        reader = PdfReader(io.BytesIO(pdf_bytes))
        pages_text = []
        for i, page in enumerate(reader.pages, start=1):
            txt = page.extract_text() or ""
            if txt.strip():
                pages_text.append(f"## Halaman {i}\n{txt.strip()}")
        return self.add_document(filename, "\n\n".join(pages_text))

    @staticmethod
    def _split_with_overlap(text: str, max_chars: int = 550, overlap: int = 80) -> list[str]:
        if len(text) <= max_chars:
            return [text]
        chunks = []
        start = 0
        while start < len(text):
            end = min(len(text), start + max_chars)
            chunks.append(text[start:end].strip())
            if end == len(text):
                break
            start = max(0, end - overlap)
        return chunks

    _CASUAL_QUERY_SYNONYMS: dict[str, tuple[str, ...]] = {
        "telat": ("terlambat", "keterlambatan", "denda"),
        "terlambat": ("keterlambatan", "denda"),
        "balikin": ("pengembalian", "keterlambatan"),
        "kembaliin": ("pengembalian", "keterlambatan"),
        "ngembaliin": ("pengembalian", "keterlambatan"),
        "pulangin": ("pengembalian",),
        "duit": ("denda", "tarif", "pembayaran"),
        "uang": ("denda", "tarif", "pembayaran"),
        "biaya": ("denda", "tarif", "pembayaran"),
        "brp": ("berapa",),
        "brpa": ("berapa",),
        "minjem": ("pinjam", "peminjaman"),
        "pinjem": ("pinjam", "peminjaman"),
        "pinjam": ("peminjaman", "durasi", "maksimal"),
        "perpanjangin": ("perpanjangan",),
        "panjangin": ("perpanjangan",),
        "biji": ("eksemplar",),
        "buah": ("eksemplar",),
        "gimana": ("bagaimana", "cara"),
        "gmn": ("bagaimana", "cara"),
        "ga": ("tidak",),
        "gak": ("tidak",),
        "gk": ("tidak",),
        "ngga": ("tidak",),
        "nggak": ("tidak",),
        "jurnal": ("journal", "sso", "remote"),
        "ejournal": ("journal", "sso", "remote"),
        "ebook": ("book", "sso", "remote"),
        "kos": ("rumah", "remote", "sso"),
        "kosan": ("rumah", "remote", "sso"),
        "wisuda": ("bebas", "pustaka", "repositori", "yudisium"),
        "lulus": ("bebas", "pustaka", "repositori", "yudisium"),
        "skripsi": ("bebas", "pustaka", "repositori", "tesis"),
        "kopi": ("makanan", "minuman", "air", "mineral"),
        "jajan": ("makanan", "minuman", "air", "mineral"),
        "makan": ("makanan", "minuman"),
        "minum": ("minuman", "air", "mineral"),
        "ngopi": ("makanan", "minuman", "air", "mineral"),
        "booking": ("reservasi", "pemesanan", "ruang", "diskusi"),
        "pesan": ("reservasi", "pemesanan", "ruang", "diskusi"),
        "ilang": ("hilang", "penggantian"),
        "sobek": ("rusak", "robek", "penggantian"),
        "operasional": ("jam", "layanan", "buka", "tutup"),
        "jadwal": ("jam", "layanan", "buka", "tutup"),
        "buka": ("jam", "layanan", "operasional"),
        "weekend": ("sabtu", "minggu", "jam", "layanan"),
        "maba": ("mahasiswa", "s1", "d3"),
        "titip": ("penitipan", "loker", "tas"),
        "sewa": ("loker", "biaya", "penitipan"),
        "usul": ("usulan", "pengadaan", "koleksi"),
        "mengusulkan": ("usulan", "pengadaan", "koleksi"),
        "req": ("usulan", "pengadaan", "koleksi"),
        "request": ("usulan", "pengadaan", "koleksi"),
        "tgl": ("tanggal", "libur", "jatuh", "tempo"),
    }

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        return re.findall(r"[a-z0-9]+", text.lower())

    @classmethod
    def _expand_query_tokens(cls, query: str) -> list[str]:
        base = cls._tokenize(query)
        expanded = list(base)
        for tok in base:
            expanded.extend(cls._CASUAL_QUERY_SYNONYMS.get(tok, ()))
        return expanded

    def _keyword_score(self, query: str, chunk: DocumentChunk) -> float:
        q_tokens = set(self._expand_query_tokens(query))
        if not q_tokens:
            return 0.0
        doc_text = f"{chunk.section} {chunk.text}"
        d_tokens = self._tokenize(doc_text)
        if not d_tokens:
            return 0.0
        d_set = set(d_tokens)
        overlap = len(q_tokens & d_set)
        # Bonus untuk kecocokan di judul seksi
        sec_tokens = set(self._tokenize(chunk.section))
        sec_bonus = 0.35 * len(q_tokens & sec_tokens)
        return (overlap + sec_bonus) / math.sqrt(len(q_tokens) * len(d_set) + 1)

    def _ensure_embeddings(self, client) -> bool:
        """Menghitung embedding dokumen yang belum di-embed (dengan caching & fallback model)."""
        pending = [c for c in self.chunks if c.embedding is None]
        if not pending and self._working_embedding_model:
            return True
        if not pending:
            self._working_embedding_model = get_embedding_candidates()[0]
            return True

        from google.genai import types

        texts = [f"{c.section}\n{c.text}" for c in pending]
        batch_contents = [
            types.Content(parts=[types.Part.from_text(text=t)]) for t in texts
        ]
        candidates = (
            [self._working_embedding_model]
            if self._working_embedding_model
            else get_embedding_candidates()
        )
        for emb_model in candidates:
            try:
                res = client.models.embed_content(
                    model=emb_model,
                    contents=batch_contents,
                )
                embeddings = getattr(res, "embeddings", None) or []
                if len(embeddings) == len(pending):
                    for chunk, emb in zip(pending, embeddings):
                        chunk.embedding = list(emb.values)
                    self._working_embedding_model = emb_model
                    return True
                for chunk, text in zip(pending, texts):
                    single_res = client.models.embed_content(
                        model=emb_model,
                        contents=text,
                    )
                    chunk.embedding = list(single_res.embeddings[0].values)
                self._working_embedding_model = emb_model
                return True
            except Exception:
                continue
        return False

    def retrieve(self, query: str, top_k: int = 4, client=None) -> list[dict]:
        """Mengambil top_k potongan paling relevan beserta metadata sitasi."""
        cache_key = f"{query.strip().lower()}::{top_k}"
        if cache_key in self._query_cache:
            return self._query_cache[cache_key]

        scored: list[tuple[float, DocumentChunk]] = []
        used_vector = False

        if (
            client is not None
            and has_valid_api_key()
            and self._ensure_embeddings(client)
            and all(c.embedding is not None for c in self.chunks)
        ):
            try:
                emb_model = self._working_embedding_model or get_embedding_candidates()[0]
                q_res = client.models.embed_content(
                    model=emb_model,
                    contents=query,
                )
                q_vec = np.array(q_res.embeddings[0].values, dtype=np.float32)
                q_norm = np.linalg.norm(q_vec) + 1e-9
                for chunk in self.chunks:
                    if chunk.embedding is not None:
                        c_vec = np.array(chunk.embedding, dtype=np.float32)
                        sim = float(np.dot(q_vec, c_vec) / (q_norm * (np.linalg.norm(c_vec) + 1e-9)))
                        # Gabungkan skor semantik + keyword ringan (hybrid)
                        kw = self._keyword_score(query, chunk)
                        scored.append((0.75 * sim + 0.25 * kw, chunk))
                used_vector = True
            except Exception:
                scored = []

        if not used_vector:
            for chunk in self.chunks:
                scored.append((self._keyword_score(query, chunk), chunk))

        scored.sort(key=lambda x: x[0], reverse=True)
        results = []
        for score, chunk in scored[:top_k]:
            if score <= 0.01 and results:
                continue
            results.append({
                "chunk_id": chunk.chunk_id,
                "source": chunk.source,
                "section": chunk.section,
                "score": round(score, 4),
                "text": chunk.text,
            })

        self._query_cache[cache_key] = results
        return results


rag_engine = LibraryRAG()
