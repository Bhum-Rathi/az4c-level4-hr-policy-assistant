"""Measure retrieval and extractive answers on the same hand-written questions."""
import argparse
import re
import statistics
import time

from assistant.extract import extract_answer
from assistant.qa import load_handbook
from assistant.retrieval import get_index
from .cases import CASES


def normalize(text: str) -> str:
    return " ".join(re.sub(r"(?<=\d),(?=\d)", "", text.lower()).split())


def measure(method: str, verbose: bool = False) -> dict:
    index = get_index(load_handbook())
    start = time.perf_counter()
    cold_semantic = method != "bm25" and index._semantic is None
    if method != "bm25":
        index.semantic_scores("warm up")
    build_ms = (time.perf_counter() - start) * 1000 if cold_semantic else None
    section_ok = fact_ok = answer_ok = refused = missed = 0
    times = []
    for question, expected, facts in CASES:
        start = time.perf_counter()
        section = index.find(question, method)
        answer = extract_answer(question, section) if section else ""
        if not answer:
            section = None
        times.append((time.perf_counter() - start) * 1000)
        actual = section.name.split()[0] if section else None
        section_ok += actual == expected
        fact_matches = (actual is None if expected is None else
                        bool(answer) and all(normalize(f) in normalize(answer) for f in facts))
        answer_ok += fact_matches
        correct = actual == expected and fact_matches
        fact_ok += correct
        if expected is None:
            refused += actual is None
        elif actual is None:
            missed += 1
        if verbose and not correct:
            print(f"FAIL {question} | expected {expected}, got {actual} | {answer[:180]}")
    return {"method": method, "questions": len(CASES), "section": section_ok,
            "answer_correct": answer_ok, "fact_and_section": fact_ok, "refusals": refused,
            "out_of_scope": sum(c[1] is None for c in CASES),
            "false_refusals": missed, "answerable": sum(c[1] is not None for c in CASES),
            "mean_ms": statistics.mean(times), "median_ms": statistics.median(times),
            "semantic_warmup_ms": build_ms}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    for method in ("bm25", "semantic", "hybrid"):
        result = measure(method, args.verbose)
        print({k: round(v, 2) if isinstance(v, float) else v for k, v in result.items()})
