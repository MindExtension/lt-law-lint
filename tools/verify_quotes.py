#!/usr/bin/env python3
"""Mašininė citatų patikra: ar skaitytojo cituoti žodžiai tikrai yra nurodytoje nuostatoje.

Naudojimas:
  python3 tools/verify_quotes.py data/reading/first-reading-viii.jsonl

Į tą patį aplanką įrašo <vardas>.checked.jsonl su papildomais laukais:
  q_ok, q2_ok  (true/false/null)
Radinys su neatitinkančia citata laikomas nepatikimu ir toliau neina.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def norm(s):
    s = (s or "").replace("\xa0", " ").replace("“", '"').replace("„", '"').replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", s).strip().lower()


def main():
    src = Path(sys.argv[1])
    prov = {}
    for l in (ROOT / "data" / "provisions.jsonl").open(encoding="utf-8"):
        r = json.loads(l)
        prov[r["id"]] = norm(r["text"])
    out = src.with_suffix(".checked.jsonl")
    n = bad = 0
    with src.open(encoding="utf-8") as f, out.open("w", encoding="utf-8") as g:
        for line in f:
            line = line.strip()
            if not line:
                continue
            d = json.loads(line)
            n += 1
            d["q_ok"] = norm(d.get("q")) in prov.get(d.get("id"), "") if d.get("q") else None
            if d.get("q2"):
                tgt = d.get("related_id") or d.get("id")
                d["q2_ok"] = norm(d["q2"]) in prov.get(tgt, "") or norm(d["q2"]) in prov.get(d.get("id"), "")
            else:
                d["q2_ok"] = None
            if d["q_ok"] is False or d["q2_ok"] is False:
                bad += 1
            g.write(json.dumps(d, ensure_ascii=False) + "\n")
    print(f"{n} radinių, {bad} su neatitinkančia citata -> {out}")


if __name__ == "__main__":
    main()
