"""Retrieval-augmented generation over academic documentation.

Embeddings
----------
* If ``OPENAI_API_KEY`` is set, OpenAI embeddings are used (384 dimensions, so
  they fit the same pgvector column as the local fallback).
* Otherwise a deterministic local embedding is used: hashing vectorizer +
  TF-IDF fitted on the knowledge corpus. This is a documented fallback, not an
  LLM, and works fully offline.

Storage
-------
Chunks and embeddings live in the database. On PostgreSQL the column is a
native pgvector ``vector`` and search uses cosine distance in SQL. On SQLite the
vectors are JSON and cosine similarity is computed in NumPy.
"""

from __future__ import annotations

import hashlib
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import Chunk, Document

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150
IDF_PATH = settings.model_dir / "embedding_tfidf.joblib"


# --------------------------------------------------------------------- chunking
def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    text = text.strip()
    if not text:
        return []
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    current = ""
    for paragraph in paragraphs:
        if len(current) + len(paragraph) + 2 <= size:
            current = f"{current}\n\n{paragraph}".strip()
            continue
        if current:
            chunks.append(current)
        if len(paragraph) <= size:
            current = paragraph
        else:
            start = 0
            while start < len(paragraph):
                chunks.append(paragraph[start : start + size])
                start += size - overlap
            current = ""
    if current:
        chunks.append(current)
    return chunks


# ------------------------------------------------------------------- embeddings
class EmbeddingService:
    @property
    def uses_openai(self) -> bool:
        return bool(settings.openai_api_key)

    def _openai_embed(self, texts: list[str]) -> np.ndarray:
        from openai import OpenAI

        client = OpenAI(api_key=settings.openai_api_key)
        response = client.embeddings.create(
            model=settings.embedding_model,
            input=texts,
            dimensions=settings.embedding_dimension,
        )
        return np.array([item.embedding for item in response.data], dtype=np.float32)

    def _local_embed(self, texts: list[str], fit: bool) -> np.ndarray:
        from sklearn.feature_extraction.text import HashingVectorizer, TfidfTransformer

        hasher = HashingVectorizer(
            n_features=settings.embedding_dimension,
            alternate_sign=False,
            norm=None,
            ngram_range=(1, 2),
            lowercase=True,
        )
        matrix = hasher.transform(texts)
        if fit:
            transformer = TfidfTransformer()
            matrix = transformer.fit_transform(matrix)
            settings.model_dir.mkdir(parents=True, exist_ok=True)
            joblib.dump(transformer, IDF_PATH)
        else:
            if not IDF_PATH.exists():
                raise RuntimeError(
                    "Local embedding index is not fitted. Run: "
                    "python scripts/ingest_knowledge.py --rebuild"
                )
            transformer = joblib.load(IDF_PATH)
            matrix = transformer.transform(matrix)
        dense = np.asarray(matrix.todense(), dtype=np.float32)
        norms = np.linalg.norm(dense, axis=1, keepdims=True)
        return dense / np.clip(norms, 1e-9, None)

    def embed(self, texts: list[str], fit: bool = False) -> np.ndarray:
        if self.uses_openai:
            try:
                return self._openai_embed(texts)
            except Exception:
                pass  # fall back to the local embedding
        return self._local_embed(texts, fit=fit)


@lru_cache(maxsize=1)
def embeddings() -> EmbeddingService:
    return EmbeddingService()


# ------------------------------------------------------------------ ingestion
def _read_document(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(str(path))
        return "\n\n".join(page.extract_text() or "" for page in reader.pages)
    return path.read_text(encoding="utf-8", errors="replace")


def ingest_documents(
    db: Session, paths: list[Path], rebuild: bool = True
) -> dict[str, Any]:
    """Chunk, embed and store documentation. Returns ingestion statistics."""
    files = [p for p in paths if p.exists() and p.suffix.lower() in {".md", ".txt", ".pdf"}]
    if rebuild:
        db.execute(delete(Chunk))
        db.execute(delete(Document))
        db.commit()

    prepared: list[tuple[Path, str, str, list[str]]] = []
    for path in files:
        text = _read_document(path)
        checksum = hashlib.sha256(text.encode("utf-8")).hexdigest()
        if not rebuild and db.scalar(select(Document).where(Document.checksum == checksum)):
            continue
        chunks = chunk_text(text)
        if chunks:
            prepared.append((path, checksum, text, chunks))

    all_chunks = [chunk for _, _, _, chunks in prepared for chunk in chunks]
    if not all_chunks:
        return {"documents": 0, "chunks": 0, "embedding": "existing"}
    vectors = embeddings().embed(all_chunks, fit=True)

    offset = 0
    for path, checksum, text, chunks in prepared:
        title = _title_for(path, text)
        document = Document(
            title=title,
            source=str(path.relative_to(settings.data_dir.parent))
            if path.is_relative_to(settings.data_dir.parent)
            else str(path),
            category=path.parent.name,
            checksum=checksum,
        )
        db.add(document)
        db.flush()
        for index, chunk in enumerate(chunks):
            db.add(
                Chunk(
                    document_id=document.id,
                    chunk_index=index,
                    content=chunk,
                    embedding=vectors[offset + index].tolist(),
                    chunk_metadata={"title": title, "source": document.source},
                )
            )
        offset += len(chunks)
    db.commit()
    return {
        "documents": len(prepared),
        "chunks": len(all_chunks),
        "embedding": "openai" if embeddings().uses_openai else "local-tfidf-hashing",
    }


def _title_for(path: Path, text: str) -> str:
    for line in text.splitlines():
        if line.startswith("#"):
            return line.lstrip("# ").strip()
    return path.stem.replace("_", " ").title()


# ------------------------------------------------------------------- retrieval
def _cosine(query: np.ndarray, matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=1)
    return (matrix @ query) / np.clip(norms, 1e-9, None)


def retrieve(db: Session, query: str, top_k: int = 5) -> list[dict[str, Any]]:
    if not query.strip():
        return []
    query_vector = embeddings().embed([query], fit=False)[0]
    dialect = db.bind.dialect.name if db.bind is not None else "sqlite"

    if dialect == "postgresql":
        try:
            distance = Chunk.embedding.cosine_distance(query_vector.tolist())
            rows = db.execute(
                select(Chunk, Document, distance.label("distance"))
                .join(Document, Chunk.document_id == Document.id)
                .order_by(distance)
                .limit(top_k)
            ).all()
            return [
                {
                    "chunk_id": chunk.id,
                    "document_id": document.id,
                    "title": document.title,
                    "source": document.source,
                    "category": document.category,
                    "content": chunk.content,
                    "score": round(1 - float(dist), 4),
                }
                for chunk, document, dist in rows
            ]
        except Exception:
            pass  # fall through to in-Python scoring

    rows = db.execute(select(Chunk, Document).join(Document, Chunk.document_id == Document.id)).all()
    if not rows:
        return []
    matrix = np.array([chunk.embedding for chunk, _ in rows], dtype=np.float32)
    scores = _cosine(query_vector, matrix)
    order = np.argsort(-scores)[:top_k]
    results = []
    for index in order:
        chunk, document = rows[int(index)]
        results.append(
            {
                "chunk_id": chunk.id,
                "document_id": document.id,
                "title": document.title,
                "source": document.source,
                "category": document.category,
                "content": chunk.content,
                "score": round(float(scores[int(index)]), 4),
            }
        )
    return results


def knowledge_stats(db: Session) -> dict[str, Any]:
    documents = db.scalars(select(Document)).all()
    chunk_count = db.scalar(select(Chunk.id).limit(1))
    return {
        "documents": len(documents),
        "chunks": int(db.query(Chunk).count()) if chunk_count else 0,
        "embedding": "openai" if embeddings().uses_openai else "local-tfidf-hashing",
        "categories": sorted({d.category for d in documents}),
        "titles": [d.title for d in documents],
    }
