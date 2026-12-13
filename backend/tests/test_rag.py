"""RAG chunking and retrieval-quality tests."""

from __future__ import annotations

from pathlib import Path

from app.services.rag import chunk_text

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_chunk_text_splits_long_content():
    text = "First paragraph.\n\n" + ("word " * 600)
    chunks = chunk_text(text, size=200, overlap=20)
    assert len(chunks) > 1
    assert all(len(chunk) <= 220 for chunk in chunks)


def test_chunk_text_empty():
    assert chunk_text("   ") == []


def test_retrieval_quality(db_session, tmp_path, monkeypatch):
    import app.services.rag as rag

    monkeypatch.setattr(rag, "IDF_PATH", tmp_path / "idf.joblib")
    documents = sorted((REPO_ROOT / "docs" / "knowledge").glob("*.md"))
    stats = rag.ingest_documents(db_session, documents, rebuild=True)
    assert stats["documents"] >= 5
    assert stats["chunks"] > 0

    methodology = rag.retrieve(db_session, "What is the day 60 prediction cutoff?", top_k=3)
    assert any("Methodology" in hit["title"] for hit in methodology[:2])

    faq = rag.retrieve(db_session, "Can the platform email a student automatically?", top_k=3)
    assert any("Frequently Asked" in hit["title"] for hit in faq[:2])

    for hit in methodology:
        assert -0.01 <= hit["score"] <= 1.01
        assert hit["source"]
        assert hit["content"]

    empty = rag.retrieve(db_session, "", top_k=3)
    assert empty == []
