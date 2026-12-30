"""python evaluate.py cases.csv  (أعمدة: question,expected)"""
import csv, sys
from sqlalchemy.orm import Session
from app.core.db import engine
from app.services.rag import answer

with open(sys.argv[1], encoding="utf-8-sig") as f, Session(engine) as db:
    rows = list(csv.DictReader(f))
    ok = 0
    for r in rows:
        got = answer(db, r["question"], "customer")["text"]
        hit = r["expected"].strip() in got
        ok += hit
        print("PASS" if hit else "FAIL", r["question"], "->", got)
    print(f"{ok}/{len(rows)}")
