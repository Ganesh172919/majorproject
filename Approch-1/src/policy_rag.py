"""Hybrid retrieval over the policy knowledge base (offline RAG).

Corpus: Markdown documents in ``Approch-1/knowledge/policy``. Each document
starts with ``<!-- code: POL | title: ... | version: ... -->`` and each
numbered ``## n.m Heading`` section becomes one citable chunk, e.g. ``POL-4.2``.

Retrieval combines two lexical rankers and fuses them with reciprocal rank
fusion (RRF, Cormack, Clarke & Buettcher, SIGIR 2009, k = 60):

* Okapi BM25 (Robertson & Zaragoza, 2009) with k1 = 1.5 and b = 0.75.
* TF-IDF cosine similarity over word unigrams and bigrams.

No network or embedding model is required, so retrieval and its citations work
offline and are deterministic. Generated explanations may only cite chunk ids
that this module returned (see ``verify_citations``).
"""
from __future__ import annotations

import hashlib
import math
import re
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

POLICY_DIR = Path(__file__).resolve().parents[1] / "knowledge" / "policy"
HEADER = re.compile(r"<!--\s*code:\s*(?P<code>[A-Z]+)\s*\|\s*title:\s*(?P<title>[^|]+?)\s*\|\s*version:\s*(?P<version>[^ ]+)\s*-->")
SECTION = re.compile(r"^##\s+(?P<number>\d+(?:\.\d+)*)\s+(?P<heading>.+?)\s*$", re.M)
TOKEN = re.compile(r"[a-z0-9]+(?:\.[0-9]+)?")
STOPWORDS = frozenset("""a an and are as at be by for from has have in is it its of on or that the this to was were
will with which when who whom not no any all each every may must can should than then there these those under
over into per such do does did so if""".split())
RRF_K = 60


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    doc_code: str
    doc_title: str
    version: str
    section: str
    heading: str
    text: str
    source: str


def _stem(token: str) -> str:
    for suffix in ("ations", "ation", "ings", "ing", "ies", "ed", "es", "s"):
        if len(token) > len(suffix) + 3 and token.endswith(suffix):
            return token[: -len(suffix)] + ("y" if suffix == "ies" else "")
    return token


def tokenize(text: str) -> List[str]:
    return [_stem(t) for t in TOKEN.findall(text.lower()) if t not in STOPWORDS]


def _parse(path: Path) -> List[Chunk]:
    raw = path.read_text(encoding="utf-8")
    header = HEADER.search(raw)
    if not header:
        raise ValueError(f"{path.name}: missing knowledge header comment")
    code, title, version = header.group("code"), header.group("title").strip(), header.group("version")
    sections = list(SECTION.finditer(raw))
    chunks = []
    for index, match in enumerate(sections):
        end = sections[index + 1].start() if index + 1 < len(sections) else len(raw)
        body = raw[match.end():end].strip()
        chunks.append(Chunk(f"{code}-{match.group('number')}", code, title, version, match.group("number"),
                            match.group("heading"), body, f"Approch-1/knowledge/policy/{path.name}"))
    return chunks


class HybridIndex:
    def __init__(self, chunks: Sequence[Chunk], k1: float = 1.5, b: float = 0.75):
        if not chunks:
            raise ValueError("Empty policy corpus")
        self.chunks = list(chunks)
        self.by_id = {chunk.chunk_id: chunk for chunk in self.chunks}
        docs = [tokenize(f"{c.heading} {c.heading} {c.text}") for c in self.chunks]  # heading weighted twice
        self.k1, self.b = k1, b
        self.doc_len = np.array([len(d) for d in docs], dtype=float)
        self.avg_len = float(self.doc_len.mean())
        self.term_freqs = [Counter(d) for d in docs]
        df = Counter(term for d in docs for term in set(d))
        n = len(docs)
        self.idf = {term: math.log(1 + (n - freq + 0.5) / (freq + 0.5)) for term, freq in df.items()}
        self.vectorizer = TfidfVectorizer(tokenizer=tokenize, preprocessor=None, lowercase=False,
                                          token_pattern=None, ngram_range=(1, 2), sublinear_tf=True)
        self.matrix = self.vectorizer.fit_transform([f"{c.heading} {c.text}" for c in self.chunks])
        self.fingerprint = hashlib.sha256("".join(c.chunk_id + c.text for c in self.chunks).encode()).hexdigest()[:16]

    def bm25(self, query_terms: List[str]) -> np.ndarray:
        scores = np.zeros(len(self.chunks))
        for i, tf in enumerate(self.term_freqs):
            norm = self.k1 * (1 - self.b + self.b * self.doc_len[i] / self.avg_len)
            scores[i] = sum(self.idf.get(t, 0.0) * tf[t] * (self.k1 + 1) / (tf[t] + norm) for t in query_terms if t in tf)
        return scores

    def tfidf(self, query: str) -> np.ndarray:
        vector = self.vectorizer.transform([query])
        return (self.matrix @ vector.T).toarray().ravel()

    def search(self, query: str, k: int = 5, doc_codes: Optional[Iterable[str]] = None) -> List[Dict[str, Any]]:
        terms = tokenize(query)
        if not terms:
            return []
        bm, tf = self.bm25(terms), self.tfidf(query)
        allowed = np.array([doc_codes is None or c.doc_code in set(doc_codes) for c in self.chunks])
        fused = np.zeros(len(self.chunks))
        ranks = {}
        for name, scores in (("bm25", bm), ("tfidf", tf)):
            order = [i for i in np.argsort(-scores, kind="stable") if scores[i] > 0 and allowed[i]]
            ranks[name] = {i: r for r, i in enumerate(order, start=1)}
            for i, r in ranks[name].items():
                fused[i] += 1.0 / (RRF_K + r)
        order = [i for i in np.argsort(-fused, kind="stable") if fused[i] > 0][:k]
        return [{
            **self._public(self.chunks[i]), "rank": position,
            "rrf_score": round(float(fused[i]), 6), "bm25": round(float(bm[i]), 4), "tfidf": round(float(tf[i]), 4),
            "bm25_rank": ranks["bm25"].get(i), "tfidf_rank": ranks["tfidf"].get(i),
        } for position, i in enumerate(order, start=1)]

    @staticmethod
    def _public(chunk: Chunk) -> Dict[str, Any]:
        return {"chunk_id": chunk.chunk_id, "doc_code": chunk.doc_code, "doc_title": chunk.doc_title,
                "version": chunk.version, "section": chunk.section, "heading": chunk.heading,
                "text": chunk.text, "source": chunk.source}

    def get(self, chunk_id: str) -> Optional[Dict[str, Any]]:
        chunk = self.by_id.get(chunk_id)
        return self._public(chunk) if chunk else None


@lru_cache(maxsize=1)
def get_index() -> HybridIndex:
    chunks = [chunk for path in sorted(POLICY_DIR.glob("*.md")) for chunk in _parse(path)]
    ids = [c.chunk_id for c in chunks]
    duplicates = {i for i in ids if ids.count(i) > 1}
    if duplicates:
        raise ValueError(f"Duplicate policy chunk ids: {sorted(duplicates)}")
    return HybridIndex(chunks)


def corpus_summary() -> Dict[str, Any]:
    index = get_index()
    documents: Dict[str, Dict[str, Any]] = {}
    for chunk in index.chunks:
        entry = documents.setdefault(chunk.doc_code, {"code": chunk.doc_code, "title": chunk.doc_title,
                                                        "version": chunk.version, "source": chunk.source, "sections": []})
        entry["sections"].append({"chunk_id": chunk.chunk_id, "heading": chunk.heading})
    return {"documents": list(documents.values()), "chunks": len(index.chunks), "fingerprint": index.fingerprint,
            "retrieval": "Okapi BM25 (k1=1.5, b=0.75) + TF-IDF cosine (1-2 grams), reciprocal rank fusion k=60"}


def claim_query(claim: Dict[str, Any], fired_rules: Sequence[Dict[str, Any]]) -> str:
    """Natural-language retrieval query built from measured facts, not from the label."""
    parts = [f"{claim.get('ClaimType', '')} claim", f"{claim.get('ProviderSpecialty', '')} specialty",
             f"submitted by {claim.get('ClaimSubmissionMethod', '')}"]
    parts += [f"{rule['typology']} {rule['detail']}" for rule in fired_rules]
    if not fired_rules:
        parts.append("routine processing human review required documents itemized bill")
    return " ".join(parts)


def evidence_for_claim(claim: Dict[str, Any], fired_rules: Sequence[Dict[str, Any]], k: int = 4) -> Dict[str, Any]:
    """Cited clauses: those referenced by fired rules first, then hybrid-retrieved context."""
    index = get_index()
    cited: Dict[str, Dict[str, Any]] = {}
    for rule in fired_rules:
        for ref in rule.get("policy_refs", []):
            chunk = index.get(ref)
            if chunk:
                item = cited.setdefault(ref, {**chunk, "why": "rule_reference", "rules": []})
                item["rules"].append(rule["id"])
    query = claim_query(claim, fired_rules)
    retrieved = index.search(query, k=k + len(cited))
    added = 0
    for hit in retrieved:
        if hit["chunk_id"] in cited:
            cited[hit["chunk_id"]].update(rank=hit["rank"], rrf_score=hit["rrf_score"])
        elif added < k:
            cited[hit["chunk_id"]] = {**hit, "why": "retrieved", "rules": []}
            added += 1
    return {"query": query, "clauses": list(cited.values()), "corpus_fingerprint": index.fingerprint}


def verify_citations(text: str, allowed_ids: Iterable[str]) -> Dict[str, Any]:
    """Every [XXX-n.m] citation in generated text must come from the retrieved set."""
    found = re.findall(r"\b([A-Z]{3}-\d+(?:\.\d+)*)\b", text)
    allowed = set(allowed_ids)
    unknown = sorted({cid for cid in found if cid not in allowed})
    return {"citations": sorted(set(found)), "unsupported": unknown, "valid": not unknown}
