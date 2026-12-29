"""Section parsing and local retrieval. Each result retains its handbook heading."""
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
import math
import os
import re


@dataclass
class Section:
    name: str
    chapter: str
    body: str


def parse_sections(markdown: str) -> list[Section]:
    sections = []
    chapter = ""
    name = ""
    lines = []
    for line in markdown.splitlines():
        if line.startswith("## ") or line.startswith("### "):
            if name:
                sections.append(Section(name, chapter, "\n".join(lines).strip()))
                name, lines = "", []
            if line.startswith("## "):
                chapter = line[3:].strip()
            else:
                name = line[4:].strip()
        elif name:
            lines.append(line)
    if name:
        sections.append(Section(name, chapter, "\n".join(lines).strip()))
    # Appendix A explicitly contains superseded policies.
    return [s for s in sections if not s.name.startswith("A.")]


STOP = set("""
a an the i me my mine you your we our do does did can could would should is are
was were be been being have has had to of for in on at by from with and or if
it its this that what which who when where why how many much get gets got
company employee employees policy rules rule please tell about allowed long
soon far entitlement entitled due am happens must give as
""".split())

ALIASES = {
    "wfh": "home", "remote": "home", "vacation": "earned",
    "annual": "annual", "leaves": "leave", "days": "day", "weeks": "week",
    "months": "month", "hours": "hour", "years": "year",
    "resign": "resignation", "resigning": "resignation",
    "laptop": "laptop", "parents": "parent", "managers": "manager",
    "reimbursement": "reimburse", "reimbursed": "reimburse",
    "expenses": "expense", "holidays": "holiday", "certifications": "certification",
    "sick": "sick", "probationary": "probation", "salary": "salary",
    "combining": "combine", "combined": "combine", "receipts": "receipt",
    "required": "require", "requires": "require", "requiring": "require",
    "ahead": "advance", "monthly": "month", "extended": "extend",
    "quit": "resignation", "quitting": "resignation",
    "lose": "lost", "losing": "lost", "broadband": "internet",
    "certificates": "certificate", "wedding": "marriage",
    "stipend": "allowance", "bills": "bill",
}


def tokens(text: str) -> list[str]:
    text = re.sub(r"\btime\s+off\b", "leave", text, flags=re.IGNORECASE)
    text = re.sub(r"\bannual\s+leave\b", "earned leave", text, flags=re.IGNORECASE)
    words = re.findall(r"[a-z]+|\d+(?:\.\d+)?", text.lower())
    return [ALIASES.get(w, w) for w in words if w not in STOP]


@lru_cache(maxsize=1)
def embedding_model():
    # Sentence Transformers uses PyTorch for this model.
    os.environ.setdefault("USE_TF", "0")
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", device="cpu")


class BM25:
    def __init__(self, documents: list[str]):
        self.docs = [Counter(tokens(d)) for d in documents]
        self.lengths = [sum(d.values()) for d in self.docs]
        self.average = sum(self.lengths) / max(len(self.lengths), 1)
        self.df = Counter(w for d in self.docs for w in d)

    def idf(self, word: str) -> float:
        return math.log(1 + (len(self.docs) - self.df[word] + 0.5) / (self.df[word] + 0.5))

    def scores(self, query: str) -> list[float]:
        words = set(tokens(query))
        scores = []
        for doc, length in zip(self.docs, self.lengths):
            norm = 1.5 * (0.25 + 0.75 * length / (self.average or 1))
            scores.append(sum(self.idf(w) * doc[w] * 2.5 / (doc[w] + norm)
                              for w in words if doc[w]))
        return scores


class Index:
    def __init__(self, markdown: str):
        self.sections = parse_sections(markdown)
        # Repeat the heading to give the policy topic extra weight.
        self.documents = [
            f"{s.name} {s.name} {s.chapter} {s.body}" for s in self.sections
        ]
        self.keyword = BM25(self.documents)
        self._semantic = None

    def semantic_scores(self, question: str) -> list[float]:
        if self._semantic is None:
            self._semantic = embedding_model().encode(
                self.documents, normalize_embeddings=True, show_progress_bar=False)
        query = embedding_model().encode(
            [question], normalize_embeddings=True, show_progress_bar=False)
        return (self._semantic @ query.T).ravel().tolist()

    def rank(self, question: str, method: str = "bm25") -> list[tuple[int, float]]:
        keyword = self.keyword.scores(question)
        words = set(tokens(question))
        # A match in the section heading is usually more specific than a body mention.
        keyword = [score + 1.5 * sum(self.keyword.idf(w) for w in words & set(tokens(s.name)))
                   for score, s in zip(keyword, self.sections)]
        if method == "bm25":
            scores = keyword
        elif method == "semantic":
            scores = self.semantic_scores(question)
        elif method == "hybrid":
            semantic = self.semantic_scores(question)
            peak = max(keyword, default=0) or 1
            scores = [0.65 * k / peak + 0.35 * max(s, 0)
                      for k, s in zip(keyword, semantic)]
        else:
            raise ValueError("Unknown retrieval method")
        return sorted(enumerate(scores), key=lambda pair: pair[1], reverse=True)

    def covered(self, question: str, section: Section) -> bool:
        words = set(tokens(question))
        if not words:
            return False
        # An unknown subject (for example, parking or gym) cannot be supported.
        if any(self.keyword.df[w] == 0 for w in words):
            return False
        title = set(tokens(section.name))
        body = set(tokens(section.body))
        matched = words & (title | body)
        # Require meaningful overlap, including at least one relatively rare word.
        count = len(self.sections)
        rare_limit = min(2.2, math.log(1 + max(count - 0.5, 0.5) / 1.5))
        rare = [w for w in matched if self.keyword.idf(w) >= rare_limit]
        query_tokens = tokens(question)
        body_tokens = tokens(section.body)
        body_pairs = set(zip(body_tokens, body_tokens[1:]))
        phrase_match = any(pair in body_pairs and bool(set(pair) & title)
                           for pair in zip(query_tokens, query_tokens[1:]))
        return (bool(rare) or phrase_match) and len(matched) / len(words) >= 0.45

    def find(self, question: str, method: str = "bm25") -> Section | None:
        ranked = self.rank(question, method)
        for i, score in ranked[:5]:
            section = self.sections[i]
            if score > 0 and self.covered(question, section):
                return section
        return None


@lru_cache(maxsize=2)
def get_index(markdown: str) -> Index:
    return Index(markdown)
