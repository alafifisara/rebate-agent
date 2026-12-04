"""Split the source documents into page chunks for search: python -m rag.ingest"""
import json
import logging
import unicodedata
from pathlib import Path

import yaml
from pypdf import PdfReader

from config import DATA_DIR

TXT_CHUNK_CHARS = 1500


def _clean(text: str) -> str:
    return unicodedata.normalize("NFKC", text).strip()  # NFKC turns ligatures like "ﬁ" into "fi"


def _pdf_pages(path: Path) -> list[tuple[int, str]]:
    logging.getLogger("pypdf").setLevel(logging.ERROR)  # font-encoding warnings are noise here
    out = []
    for i, page in enumerate(PdfReader(path).pages, start=1):
        text = _clean(page.extract_text() or "")
        if text:
            out.append((i, text))
    return out


def _txt_chunks(path: Path) -> list[tuple[int, str]]:
    paras = [p.strip() for p in path.read_text(encoding="utf-8").split("\n\n") if p.strip()]
    chunks, cur = [], ""
    for p in paras:
        if cur and len(cur) + len(p) + 2 > TXT_CHUNK_CHARS:
            chunks.append(cur)
            cur = ""
        cur = f"{cur}\n\n{p}" if cur else p
    if cur:
        chunks.append(cur)
    return [(i, _clean(c)) for i, c in enumerate(chunks, start=1)]


def ingest(docs_dir: Path = DATA_DIR / "docs") -> int:
    docs_dir = Path(docs_dir)
    manifest = yaml.safe_load((docs_dir / "manifest.yaml").read_text(encoding="utf-8"))
    chunks = []
    for doc in manifest:
        path = docs_dir / doc["file"]
        pages = _pdf_pages(path) if path.suffix.lower() == ".pdf" else _txt_chunks(path)
        for page, text in pages:
            chunks.append({"doc_id": doc["doc_id"], "title": doc["title"], "url": doc["url"], "page": page,
                           "boost": float(doc.get("boost", 1.0)), "is_pdf": path.suffix.lower() == ".pdf", "text": text})
    (docs_dir / "chunks.json").write_text(json.dumps(chunks, ensure_ascii=False, indent=1), encoding="utf-8")
    return len(chunks)


if __name__ == "__main__":
    print(f"wrote {ingest()} chunks")
