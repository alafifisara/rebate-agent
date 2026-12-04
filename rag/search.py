"""BM25 search over the page chunks written by rag.ingest."""
import json
import re
from dataclasses import dataclass
from pathlib import Path

from rank_bm25 import BM25Okapi

from config import DATA_DIR

MAX_TEXT = 1200
STOPWORDS = frozenset(
    "a an and are as at be by can do does for from how i if in is it its me my of on or our so that the their "
    "there this to was we what when where which who will with you your".split()
)


def tokenize(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9$]+", text.lower()) if t not in STOPWORDS]


@dataclass
class Hit:
    doc_id: str
    title: str
    url: str
    page: int
    text: str
    score: float
    cite_as: str = ""  # "Title, p.N" for PDFs; just the title for web pages, whose chunk numbers aren't pages


class Corpus:
    def __init__(self, chunks: list[dict]):
        self.chunks = chunks
        self._bm25 = BM25Okapi([tokenize(c["text"]) for c in chunks]) if chunks else None

    @classmethod
    def load(cls, path: Path = DATA_DIR / "docs/chunks.json") -> "Corpus":
        return cls(json.loads(Path(path).read_text(encoding="utf-8")))

    def search(self, query: str, k: int = 4) -> list[Hit]:
        terms = tokenize(query)
        if not terms or self._bm25 is None:
            return []
        scores = [s * c.get("boost", 1.0) for s, c in zip(self._bm25.get_scores(terms), self.chunks)]
        # Stable sort: equal scores keep manifest order, so the main rebate form wins ties.
        order = sorted(range(len(scores)), key=lambda i: -scores[i])[:k]
        return [Hit(c["doc_id"], c["title"], c["url"], c["page"], c["text"][:MAX_TEXT], float(scores[i]),
                    f'{c["title"]}, p.{c["page"]}' if c.get("is_pdf", True) else c["title"])
                for i in order if scores[i] > 0 for c in [self.chunks[i]]]
