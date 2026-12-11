#!/usr/bin/env python3
"""Vertinimo sluoksnio lentelės: silpnos, stiprios, apeinamos, nelygybės, įdomios vietos.

Įvestis:  data/reading/assess/*.jsonl   (priimta per tools/coverage.py ingest-assess)
Išvestis: results/assessment.jsonl, .csv, .md        viešai: weak, strong, asymmetry, notable
          private/circumventable.jsonl, .md          NE viešai: apeinamos (circumventable); katalogas gitignore

Tai vienas skaitymas su mašininiu citatų patikrinimu, BE antro patvirtinimo: vertinimas, ne klaida.
Apeinamų vietų sąrašas neskelbiamas, kol nenuspręsta: jį galima panaudoti prieš darbuotojus.
"""
import csv
import glob
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RES, PRIV = ROOT / "results", ROOT / "private"
BASE_URL = "https://www.e-tar.lt/portal/lt/legalAct/f6d686707e7011e6b969d7ae07280e89/asr"
SUP = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
FLAG_LT = {"weak": "Silpnos vietos", "strong": "Stiprios vietos", "asymmetry": "Nelygybė ir asimetrija",
           "notable": "Įdomios vietos", "circumventable": "Apeinamos vietos"}
FLAG_NOTE = {
    "weak": "Taisyklės taikymas priklauso nuo neapibrėžto vertinimo arba trūksta pasekmės, sprendėjo ar termino.",
    "strong": "Aiški riba, aiškus subjektas ir pasekmė, be plačių išimčių.",
    "asymmetry": "Panašioje padėtyje esančios šalys ar kategorijos traktuojamos skirtingai (abi vietos cituojamos).",
    "notable": "Netikėta, ypač aiškiai išspręsta ar kitaip įdomi nuostata.",
    "circumventable": "Apsauga išjungiama susitarimu ar išimtimi, kurios sąlygą valdo taisyklės adresatas.",
}


def sup(x):
    return re.sub(r"\^(\d+)", lambda m: m.group(1).translate(SUP), str(x))


def cite(pid):
    if not pid:
        return None
    p = pid.split("/")
    return f"DK {sup(p[1])} str." + (f" {sup(p[2])} d." if len(p) > 2 and p[2] != "0" else "")


def dash(t):
    t = (t or "").replace("–", "-").replace("—", "-")
    return re.sub(r'"([^"\n]+)"', "„\\1“", t)


def main():
    prov = [json.loads(l) for l in (ROOT / "data" / "provisions.jsonl").open(encoding="utf-8")]
    # skyrių eilės: pavadinimai kartojasi skirtingose Kodekso dalyse, todėl grupuojame pagal nepertraukiamas eiles
    runs = []  # [label, min_art, max_art]
    for r in prov:
        if r["straipsnis"] == "priedas":
            continue
        n = re.match(r"\d+", r["straipsnis"])
        if not n:
            continue
        a = int(n.group())
        m = re.match(r"([IVXLC]+) SKYRIUS (.*)", r["skyrius"] or "")
        label = f"{m[1]} sk. {m[2].capitalize()}" if m else "Be skyriaus (įžanga)"
        if runs and runs[-1][0] == label:
            runs[-1][2] = max(runs[-1][2], a)
        else:
            runs.append([label, a, a])

    def chapter(pid):
        a = int(re.match(r"\d+", pid.split("/")[1]).group())
        for label, lo, hi in runs:
            if lo <= a <= hi:
                return f"{label} ({lo}-{hi} str.)"
        return f"? ({a} str.)"

    rows = []
    for f in sorted(glob.glob(str(ROOT / "data" / "reading" / "assess" / "*.jsonl"))):
        for l in open(f, encoding="utf-8"):
            if l.strip():
                d = json.loads(l)
                d["citation"] = cite(d["id"])
                d["target_citation"] = cite(d.get("related_id"))
                d["chapter"] = chapter(d["id"])
                d["official_url"] = BASE_URL
                rows.append(d)
    rows.sort(key=lambda d: (d["flag"], {"high": 0, "medium": 1, "low": 2}.get(d.get("conf"), 3), d["id"]))
    public = [d for d in rows if d["flag"] != "circumventable"]
    private = [d for d in rows if d["flag"] == "circumventable"]

    RES.mkdir(exist_ok=True)
    PRIV.mkdir(exist_ok=True)
    cols = ["aid", "flag", "citation", "target_citation", "criterion", "q", "q2", "why", "conf", "official_url"]

    def dump(path, rs):
        with open(path.with_suffix(".jsonl"), "w", encoding="utf-8") as f:
            for r in rs:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        with open(path.with_suffix(".csv"), "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            w.writerows(rs)

    dump(RES / "assessment", public)
    dump(PRIV / "circumventable", private)

    def md(title, rs, intro):
        by = defaultdict(list)
        for r in rs:
            by[r["flag"]].append(r)
        L = [f"# {title}", "", intro, ""]
        cnt = defaultdict(Counter)
        for r in rs:
            cnt[r["chapter"]][r["flag"]] += 1
        flags = [f for f in ("weak", "strong", "asymmetry", "notable", "circumventable") if by.get(f)]
        L += ["## Pagal skyrių", "", "| Skyrius | " + " | ".join(FLAG_LT[f] for f in flags) + " |",
              "|---|" + "---:|" * len(flags)]
        for ch, c in cnt.items():
            L.append(f"| {ch} | " + " | ".join(str(c[f]) for f in flags) + " |")
        L.append("")
        for f in flags:
            L += [f"## {FLAG_LT[f]} ({len(by[f])})", "", FLAG_NOTE[f], ""]
            for i, r in enumerate(by[f], 1):
                L.append(f"### {i}. {r['citation']} ({dash(r['criterion'])}, patikimumas {r.get('conf', '?')})")
                L.append("")
                L.append(f"**Žodžiai:** „{dash(r['q'])}“")
                if r.get("q2"):
                    tgt = f" ({r['target_citation']})" if r.get("target_citation") else ""
                    L.append(f"**Palyginimui{tgt}:** „{dash(r['q2'])}“")
                L.append(f"**Vertinimas:** {dash(r['why'])}")
                L.append(f"**Šaltinis:** [{r['citation']}]({BASE_URL})")
                L.append("")
        return "\n".join(L)

    intro = ("Tai teksto stiprumo vertinimas, ne klaidų sąrašas. Kiekvieną žymą pateikė vienas skaitymas (Claude), "
             "kiekvienos citatos tikrumą patikrino mašina, bet antras skaitymas jų nepatvirtino, todėl jos skirtos "
             "diskusijai. Ilgesnis brūkšnys citatose pakeistas trumpu.")
    (RES / "assessment.md").write_text(md("Vertinimo žymos: Darbo kodeksas (XII-2603)", public, intro), encoding="utf-8")
    (PRIV / "circumventable.md").write_text(
        md("Apeinamos vietos: Darbo kodeksas (XII-2603), NEVIEŠA", private,
           intro + " Šis sąrašas neskelbiamas viešai, kol nenuspręsta kitaip."), encoding="utf-8")
    print(json.dumps({"viešai": len(public), "privačiai": len(private),
                      "pagal_žymą": dict(Counter(r["flag"] for r in rows))}, ensure_ascii=False))


if __name__ == "__main__":
    main()
