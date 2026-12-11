#!/usr/bin/env python3
"""Dalija Kodeksą į skaitymo dalis ir sudaro manifestą.

Įvestis:  data/provisions.jsonl
Išvestis: data/slices/NN.md            (po vieną failą skaitytojui)
          data/slices/manifest.json    (kiekvienos dalies nuostatų id sąrašas)

Taisyklės: dalis baigiasi straipsnio ribose, ne ilgesnė už MAX simbolių; naują dalį pradedame ir pasikeitus
skyriui, jei dabartinė jau didesnė už SOFT. Priedas (ES teisės aktų sąrašas) ir nuostatos be teksto
neskaitomos, bet registre pažymimos kaip `excluded`.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX, SOFT = 42000, 20000


def main():
    rows = [json.loads(l) for l in (ROOT / "data" / "provisions.jsonl").open(encoding="utf-8")]
    arts, order = {}, []
    for r in rows:
        if r["straipsnis"] not in arts:
            arts[r["straipsnis"]] = []
            order.append(r["straipsnis"])
        arts[r["straipsnis"]].append(r)

    slices, cur, size, last_sky = [], [], 0, None
    excluded = []
    for a in order:
        rs = arts[a]
        if a == "priedas":
            excluded += [(r["id"], "priedas: ES teisės aktų sąrašas") for r in rs]
            continue
        n = sum(len(r["text"]) for r in rs)
        sky = rs[0]["skyrius"]
        if cur and (size + n > MAX or (sky != last_sky and size >= SOFT)):
            slices.append(cur)
            cur, size = [], 0
        cur.append(a)
        size += n
        last_sky = sky
    if cur:
        slices.append(cur)

    outdir = ROOT / "data" / "slices"
    for f in outdir.glob("*.md"):
        f.unlink()
    manifest = {}
    for i, arts_in in enumerate(slices, 1):
        name = f"{i:02d}"
        ids, lines = [], [f"# Darbo kodeksas, dalis {name}: {arts_in[0]}-{arts_in[-1]} straipsniai\n"]
        for a in arts_in:
            rs = arts[a]
            lines.append(f"\n## DK {a} straipsnis. {rs[0]['pavadinimas'] or ''}  [{rs[0]['skyrius']} | {rs[0].get('skirsnis', '')}]\n")
            for r in rs:
                if r["text"].strip():
                    ids.append(r["id"])
                    lines.append(f"[{r['id']}] {r['text']}\n")
                else:
                    excluded.append((r["id"], "tuščia nuostata (tik antraštė)"))
        (outdir / f"{name}.md").write_text("\n".join(lines), encoding="utf-8")
        manifest[name] = {"file": f"data/slices/{name}.md", "articles": [arts_in[0], arts_in[-1]],
                          "ids": ids, "chars": sum(len(l) for l in lines)}
    (outdir / "manifest.json").write_text(json.dumps({"slices": manifest, "excluded": excluded},
                                                      ensure_ascii=False, indent=1), encoding="utf-8")
    tot = sum(len(v["ids"]) for v in manifest.values())
    print(f"{len(manifest)} dalių, {tot} skaitomų nuostatų, {len(excluded)} neskaitomų")
    for k, v in manifest.items():
        print(k, v["articles"], len(v["ids"]), "nuost.", v["chars"], "simb.")


if __name__ == "__main__":
    main()
