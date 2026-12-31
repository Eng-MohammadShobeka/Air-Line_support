"""Evaluate the retrieval and answer pipeline against a CSV question/expected dataset."""
import argparse
import csv
import math
import sys
from pathlib import Path


def accuracy_limit(value: str) -> float:
    limit = float(value)
    if not math.isfinite(limit) or not 0 <= limit <= 1:
        raise argparse.ArgumentTypeError("minimum accuracy must be between 0 and 1")
    return limit


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path, help="CSV file with question and expected columns")
    parser.add_argument("--minimum-accuracy", type=accuracy_limit, default=0.8)
    args = parser.parse_args()

    with args.cases.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if not reader.fieldnames or not {"question", "expected"}.issubset(reader.fieldnames):
            parser.error("CSV must contain question and expected columns")
        rows = list(reader)
    if not rows:
        parser.error("CSV must contain at least one evaluation case")

    from sqlalchemy.orm import Session
    from app.core.db import engine
    from app.services.rag import answer

    passed = 0
    with Session(engine) as db:
        for line, row in enumerate(rows, start=2):
            question = (row.get("question") or "").strip()
            expected = (row.get("expected") or "").strip()
            if not question or not expected:
                parser.error(f"CSV line {line} must have non-empty question and expected values")
            actual = answer(db, question, "customer")["text"]
            hit = expected.casefold() in actual.casefold()
            passed += hit
            print(f"{'PASS' if hit else 'FAIL'} {question} -> {actual}")

    score = passed / len(rows)
    print(f"Accuracy: {passed}/{len(rows)} ({score:.1%}); required: {args.minimum_accuracy:.1%}")
    return 0 if score >= args.minimum_accuracy else 1


if __name__ == "__main__":
    sys.exit(main())
