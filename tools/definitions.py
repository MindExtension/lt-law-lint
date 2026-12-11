#!/usr/bin/env python3
"""Apibrėžimų rodyklė: išrenka visus Kodekso apibrėžimus ir randa terminus, apibrėžtus daugiau nei vienoje vietoje.

Įvestis:  data/provisions.jsonl
Išvestis: data/definitions.jsonl         visi apibrėžimai
          data/definitions-multi.jsonl   terminai, apibrėžti ≥2 skirtingose nuostatose (palyginimui)

Atpažįstami apibrėžimai: "Terminas – apibrėžimas" (nuostatos ar punkto pradžioje) ir "(toliau – Terminas)".
Terminai grupuojami pagal vardininko formą, todėl kitomis linksniais pavartoti apibrėžimai nesugaunami; tai riba,
užfiksuota README.
"""
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RE_START = re.compile(r"^(?:\d+\)\s+|[a-ząčęėįšųūž]\)\s+)?(?P<t>[A-ZĄČĘĖĮŠŲŪŽa-ząčęėįšųūž][^.;:()–]{2,70}?)\s+–\s+(?P<d>.+)$", re.S)
RE_TOLIAU = re.compile(r"\(toliau\s+–\s+(?:„)?(?P<t>[^)“]{2,60})(?:“)?\)")


def clean(t):
    return re.sub(r"\s+", " ", t.strip().strip("„“\"").lower())


def main():
    rows = [json.loads(l) for l in (ROOT / "data" / "provisions.jsonl").open(encoding="utf-8")]
    defs = []
    for r in rows:
        t = r["text"]
        if not t:
            continue
        m = RE_START.match(t)
        # tik trumpi terminai (iki 6 žodžių), ne sakiniai
        if m and len(m["t"].split()) <= 6 and " " not in m["t"].strip()[-1:]:
            defs.append({"term": clean(m["t"]), "id": r["id"], "kind": "start", "def": m["d"][:260]})
        for m in RE_TOLIAU.finditer(t):
            defs.append({"term": clean(m["t"]), "id": r["id"], "kind": "toliau",
                         "def": t[max(0, m.start() - 160):m.start()].strip()[-160:]})
    (ROOT / "data" / "definitions.jsonl").write_text(
        "\n".join(json.dumps(d, ensure_ascii=False) for d in defs) + "\n", encoding="utf-8")
    by = defaultdict(list)
    for d in defs:
        by[d["term"]].append(d)
    multi = {k: v for k, v in by.items() if len({x["id"] for x in v}) >= 2}
    with (ROOT / "data" / "definitions-multi.jsonl").open("w", encoding="utf-8") as f:
        for k, v in sorted(multi.items()):
            f.write(json.dumps({"term": k, "definitions": v}, ensure_ascii=False) + "\n")
    # D1: visos nuostatos, kuriose apibrėžiama ar paaiškinama sąvoka (palyginimo skaitymui)
    scope = re.compile(r"suprantam|prasme|laikom[ao]s? |vadinam|reiškia|\(toliau\s+–", re.I)
    ids = [r["id"] for r in rows if r["text"] and r["straipsnis"] != "priedas"
           and (r["id"] in {d["id"] for d in defs} or scope.search(r["text"]))]
    prov = {r["id"]: r for r in rows}
    out = ["# Darbo kodeksas, dalis D1: nuostatos su apibrėžimais ir sąvokų paaiškinimais\n"]
    for i in ids:
        out.append(f"[{i}] {prov[i]['text']}\n")
    (ROOT / "data" / "slices" / "D1.md").write_text("\n".join(out), encoding="utf-8")
    mp = ROOT / "data" / "slices" / "manifest.json"
    man = json.loads(mp.read_text(encoding="utf-8"))
    man["slices"]["D1"] = {"file": "data/slices/D1.md", "articles": ["definitions", "definitions"], "ids": ids,
                           "chars": sum(len(prov[i]["text"]) for i in ids)}
    mp.write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"D1: {len(ids)} nuostatų")
    print(f"{len(defs)} apibrėžimų, {len(by)} terminų, {len(multi)} terminų su ≥2 apibrėžimais")
    for k, v in sorted(multi.items())[:15]:
        print(" ", k, [x["id"] for x in v])


if __name__ == "__main__":
    main()
