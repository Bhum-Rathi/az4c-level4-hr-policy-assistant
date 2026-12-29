"""Select short passages and table rows directly from the retrieved section."""
import re

from .retrieval import BM25, Section, tokens


def table_text(lines: list[str], question: str) -> str:
    rows = [[cell.strip() for cell in line.strip().strip("|").split("|")]
            for line in lines]
    if len(rows) < 3:
        return ""
    header = rows[0]
    data = [row for row in rows[1:] if not all(re.fullmatch(r"[-: ]+", c) for c in row)]
    query = set(tokens(question))
    scores = [len(query & set(tokens(row[0]))) + max(
        (len(query & set(tokens(cell))) for cell in row[1:]), default=0) for row in data]
    if scores and max(scores) > 0:
        data = [row for row, score in zip(data, scores) if score == max(scores)]
    return " ".join(", ".join(f"{label}: {value}" for label, value in zip(header, row)) + "."
                    for row in data)


def extract_answer(question: str, section: Section) -> str:
    body = re.split(r"\n\s*(?:Example:|How to )", section.body, maxsplit=1)[0]
    lines = body.splitlines()
    table_lines = [line for line in lines if line.strip().startswith("|")]
    prose = "\n".join(line for line in lines if not line.strip().startswith("|")).strip()
    if table_lines:
        table = table_text(table_lines, question)
        paragraphs = re.split(r"\n\s*\n", prose)
        intro = paragraphs[0]
        tail = " ".join(paragraphs[1:])
        result = f"{intro} {table} {tail}".strip()
        return result[:799] if len(result) < 800 else ""
    paragraphs = [p.strip().replace("\n", " ") for p in re.split(r"\n\s*\n", prose) if p.strip()]
    if not paragraphs:
        return ""
    full = " ".join(paragraphs)
    if len(full) <= 700:
        return full
    sentences = [s.strip() for p in paragraphs for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", p) if s.strip()]
    scores = BM25(sentences).scores(question)
    selected = []
    for i in sorted(range(len(sentences)), key=lambda i: scores[i], reverse=True):
        if scores[i] <= 0 or len(" ".join(sentences[j] for j in sorted(selected + [i]))) > 750:
            continue
        selected.append(i)
    return " ".join(sentences[i] for i in sorted(selected)) if selected else ""
