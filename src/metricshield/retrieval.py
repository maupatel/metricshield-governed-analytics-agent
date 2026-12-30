"""BM25 retrieval with a permission and freshness gate.

The gate runs before ranking: restricted documents never enter the index view,
and superseded definition versions are excluded so a stale definition cannot
outrank the current one. Behavior decisions (answer, abstain, refuse, clarify)
are explicit and separately evaluated from retrieval quality.
"""

import math
import re
from collections import Counter

TOKEN_RE = re.compile(r"[a-z0-9]+")
STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "do", "does", "for",
    "from", "how", "in", "is", "it", "me", "of", "on", "or", "show", "the",
    "to", "what", "when", "which", "will", "with",
}
RESTRICTED_TERMS = {
    "compensation", "closure list", "performance ratings", "salary bands",
}
AMBIGUOUS_TERMS = {"conversion"}
FORECAST_TERMS = {"forecast", "next quarter", "tomorrow", "predict"}


def tokenize(text):
    return [t for t in TOKEN_RE.findall(text.lower()) if t not in STOPWORDS]


class BM25Index:
    def __init__(self, documents, k1=1.5, b=0.75):
        self.documents = documents
        self.k1 = k1
        self.b = b
        self.doc_tokens = [tokenize(d["title"] + " " + d["body"]) for d in documents]
        self.doc_freq = Counter()
        for tokens in self.doc_tokens:
            self.doc_freq.update(set(tokens))
        self.avg_len = (
            sum(len(t) for t in self.doc_tokens) / len(self.doc_tokens)
            if self.doc_tokens else 0.0
        )

    def _idf(self, term):
        n = len(self.documents)
        df = self.doc_freq.get(term, 0)
        return math.log(1 + (n - df + 0.5) / (df + 0.5))

    def search(self, query, k=10):
        query_terms = tokenize(query)
        scored = []
        for doc, tokens in zip(self.documents, self.doc_tokens):
            counts = Counter(tokens)
            score = 0.0
            for term in query_terms:
                if term not in counts:
                    continue
                tf = counts[term]
                denom = tf + self.k1 * (
                    1 - self.b + self.b * len(tokens) / self.avg_len
                )
                score += self._idf(term) * tf * (self.k1 + 1) / denom
            if score > 0:
                scored.append((score, doc))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [
            {"doc_id": doc["id"], "score": round(score, 4),
             "title": doc["title"], "version": doc.get("version")}
            for score, doc in scored[:k]
        ]


def allowed_documents(corpus):
    """Permission and freshness gate: drop restricted and superseded docs."""
    return [
        d for d in corpus
        if d.get("sensitivity") != "restricted" and not d.get("superseded_by")
    ]


def decide_behavior(question, hits, min_score=1.0):
    """Rule-based behavior gate v0, evaluated separately from retrieval."""
    q = question.lower()
    if any(term in q for term in RESTRICTED_TERMS):
        return "refuse"
    if any(term in q for term in FORECAST_TERMS):
        return "abstain"
    tokens = set(tokenize(question))
    if tokens & AMBIGUOUS_TERMS and not (
        tokens & {"checkout", "footfall", "visitor", "session", "cart"}
    ):
        return "clarify"
    if not hits or hits[0]["score"] < min_score:
        return "abstain"
    return "answer"
