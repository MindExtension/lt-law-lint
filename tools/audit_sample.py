#!/usr/bin/env python3
"""Atsitiktinė kontrolė: perskaito iš naujo 10 % straipsnių, kuriuose pirmas skaitymas nieko nerado.

  python3 tools/audit_sample.py        # data/slices/A1.md + įrašas manifeste (seed 11)

Straipsniai imami visi kartu su savo nuostatomis (kontekstas išlieka), bet partijos sudėtis kita nei pirmo
skaitymo. Naujas radinys čia reiškia, kad pirmas skaitymas jį praleido.
Paleisti po make_slices.py ir definitions.py.
"""
import glob
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
prov = [json.loads(l) for l in (ROOT / "data" / "provisions.jsonl").open(encoding="utf-8")]
flagged = set()
for f in glob.glob(str(ROOT / "data" / "reading" / "faults" / "*.jsonl")):
    for l in open(f, encoding="utf-8"):
        if l.strip():
            d = json.loads(l)
            for k in ("id", "related_id"):
                if d.get(k):
                    flagged.add(d[k].split("/")[1])
arts = []
for r in prov:
    if r["straipsnis"] not in arts and r["straipsnis"] != "priedas" and r["straipsnis"] not in flagged and r["text"]:
        arts.append(r["straipsnis"])
rng = random.Random(11)
pick = sorted(rng.sample(arts, max(1, len(arts) // 10)), key=arts.index)
ids, out = [], ["# Darbo kodeksas, kontrolinė dalis A1 (atsitiktiniai straipsniai be pirmo skaitymo radinių)\n"]
for a in pick:
    rs = [r for r in prov if r["straipsnis"] == a]
    out.append(f"\n## DK {a} straipsnis. {rs[0]['pavadinimas'] or ''}\n")
    for r in rs:
        if r["text"].strip():
            ids.append(r["id"])
            out.append(f"[{r['id']}] {r['text']}\n")
(ROOT / "data" / "slices" / "A1.md").write_text("\n".join(out), encoding="utf-8")
mp = ROOT / "data" / "slices" / "manifest.json"
man = json.loads(mp.read_text(encoding="utf-8"))
man["slices"]["A1"] = {"file": "data/slices/A1.md", "articles": [pick[0], pick[-1]], "ids": ids,
                       "chars": sum(len(x) for x in out), "straipsniai": pick}
mp.write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"A1: {len(pick)} straipsnių, {len(ids)} nuostatų, {sum(len(x) for x in out)} simb.; straipsniai {pick}")
