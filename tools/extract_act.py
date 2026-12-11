#!/usr/bin/env python3
"""Iš e-TAR atvirų duomenų iškirtimo vieną aktą į data/source/.

Naudojimas:
  python3 tools/fetch_tar_dump.py data/dump/galiojantys.jsonl   # ~25 min, ~6 GB; paliekami tik galiojantys aktai
  python3 tools/extract_act.py data/dump/galiojantys.jsonl f6d686707e7011e6b969d7ae07280e89 XII-2603

Argumentai: dump failas, `dokumento_id`, trumpas pavadinimas išvesties failui.
"""
import json
import sys
from pathlib import Path

dump, doc_id, name = sys.argv[1:4]
out = Path(__file__).resolve().parent.parent / "data" / "source" / f"{name}.txt"
with open(dump, encoding="utf-8") as f:
    for line in f:
        d = json.loads(line)
        if d["dokumento_id"] == doc_id:
            out.write_text(d["tekstas_lt"], encoding="utf-8")
            print("įrašyta", out, len(d["tekstas_lt"]), "simb.", d["nuoroda"])
            break
    else:
        sys.exit("aktas nerastas")
