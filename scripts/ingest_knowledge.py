"""Ingest the documentation corpus into the RAG knowledge base.

Usage (from the repository root):
    python scripts/ingest_knowledge.py --rebuild
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.core.database import SessionLocal, init_db  # noqa: E402
from app.services.rag import ingest_documents  # noqa: E402

KNOWLEDGE_DIR = ROOT / "docs" / "knowledge"


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest documentation into pgvector/SQLite")
    parser.add_argument(
        "--rebuild", action="store_true", help="drop and re-ingest all documents (default)"
    )
    parser.add_argument(
        "--incremental", action="store_true", help="skip documents whose checksum exists"
    )
    args = parser.parse_args()

    paths = sorted(KNOWLEDGE_DIR.glob("*.md")) + sorted(KNOWLEDGE_DIR.glob("*.txt"))
    if not paths:
        raise SystemExit(f"No documents found in {KNOWLEDGE_DIR}")

    init_db()
    with SessionLocal() as db:
        stats = ingest_documents(db, paths, rebuild=not args.incremental)
    print(json.dumps({"documents_found": len(paths), **stats}, indent=2))


if __name__ == "__main__":
    main()
