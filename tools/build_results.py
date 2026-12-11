#!/usr/bin/env python3
"""Sujungia patvirtintus radinius į results/ ir sudaro rekomendacijų sąrašą.

Įvestis:
  data/candidates.jsonl                       mechaniniai kandidatai (tools/mech_checks.py)
  data/triage.jsonl                           žmogaus verdiktai mechaniniams kandidatams
  data/reading/first-reading-*.checked.jsonl  pirmas skaitymas, citatos patikrintos
  data/reading/second-reading-*.jsonl         antras (priešiškas) skaitymas

Išvestis:
  results/faults.jsonl, faults.csv, summary.json, by-family/<šeima>.jsonl,
  results/doubtful.jsonl (abejotini, neįskaičiuojami), results/recommendations.md
"""
import csv
import glob
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"
BASE_URL = "https://www.e-tar.lt/portal/lt/legalAct/f6d686707e7011e6b969d7ae07280e89/asr"
SUP = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")

FAMILY = {
    "dangling-ref": "reference", "wrong-reference": "reference",
    "duplicate-designation": "numbering", "designation-gap": "numbering", "article-gap": "numbering",
    "unbalanced-parens": "wording", "unbalanced-quotes": "wording", "drafting-error": "wording",
    "contradiction": "logic", "numeric-inconsistency": "logic", "circular": "logic",
    "conflicting-definition": "logic", "impossible-condition": "logic", "undefined-term": "logic", "gap": "logic",
}
FAMILY_LT = {"reference": "Nuorodos", "numbering": "Numeracija", "wording": "Žodžiai ir skyryba",
             "logic": "Logika", "outdated": "Pasenę"}
KIND_LT = {
    "dangling-ref": "nuoroda į neegzistuojančią nuostatą", "wrong-reference": "neteisinga nuoroda",
    "duplicate-designation": "pasikartojantis numeris", "designation-gap": "praleistas numeris",
    "article-gap": "praleistas straipsnis", "unbalanced-parens": "neuždarytas skliaustas",
    "unbalanced-quotes": "neuždarytos kabutės", "drafting-error": "žodžio forma",
    "contradiction": "prieštaravimas", "numeric-inconsistency": "skaičių neatitikimas",
    "circular": "apibrėžimas sau pačiam", "conflicting-definition": "dvi apibrėžimo reikšmės",
    "impossible-condition": "neįmanoma sąlyga", "undefined-term": "neapibrėžtas terminas", "gap": "taisyklės spraga",
}
SEV_LT = {"high": "didelė", "medium": "vidutinė", "low": "maža"}
BASIS_LT = {"mechanical": "mechaninė patikra", "reading": "skaitymas"}


def dash(t):
    """Citatose ilgesnį brūkšnį rodome trumpu (kalbos taisyklė); jsonl lieka tikslūs."""
    t = (t or "").replace("–", "-").replace("—", "-")
    return re.sub(r'"([^"\n]+)"', "„\\1“", t)


FIX = {  # rekomendacija pagal tipą
    "unbalanced-parens": "Rekomenduojama uždaryti trūkstamą skliaustą.",
    "contradiction": "Rekomenduojama nurodyti, kuri taisyklė taikoma, kai atvejai sutampa.",
    "numeric-inconsistency": "Rekomenduojama suderinti skaičius arba aiškiai nurodyti, kodėl jie skiriasi.",
    "drafting-error": "Rekomenduojama ištaisyti žodžio formą.",
    "undefined-term": "Rekomenduojama apibrėžti terminą arba nurodyti nuostatą, kurioje jis apibrėžtas.",
    "circular": "Rekomenduojama apibrėžti terminą nesiremiant juo pačiu.",
    "conflicting-definition": "Rekomenduojama nurodyti, kuris apibrėžimas pirmesnis.",
    "impossible-condition": "Rekomenduojama pašalinti arba perrašyti sąlygą, kuri niekada negali būti įvykdyta.",
    "gap": "Rekomenduojama papildyti taisyklę trūkstama šaka.",
    "dangling-ref": "Rekomenduojama ištaisyti nuorodą.",
}


def sup(x):
    return re.sub(r"\^(\d+)", lambda m: m.group(1).translate(SUP), str(x))


def cite(pid):
    """dk/138/3 -> 'DK 138 str. 3 d.'"""
    if not pid:
        return None
    p = pid.split("/")
    s = f"DK {sup(p[1])} str."
    if len(p) > 2 and p[2] != "0":
        s += f" {sup(p[2])} d."
    return s


def sha(*a):
    return hashlib.sha1("|".join(map(str, a)).encode()).hexdigest()[:12]


def jl(path):
    p = Path(path)
    if not p.exists():
        return []
    return [json.loads(l) for l in p.open(encoding="utf-8") if l.strip()]


def main():
    prov = {r["id"]: r for r in jl(ROOT / "data" / "provisions.jsonl")}
    faults, doubtful, rejected = [], [], []

    # 1. mechaniniai: tik tie, kuriems žmogus įrašė verdiktą "fault"
    triage = {(t["kind"], t["provision_id"]): t for t in jl(ROOT / "data" / "triage.jsonl")}
    for c in jl(ROOT / "data" / "candidates.jsonl"):
        t = triage.get((c["kind"], c["provision_id"]))
        if not t:
            continue
        if t["verdict"] != "fault":
            rejected.append({**c, "verdict": t["verdict"], "why": t["why"]})
            continue
        faults.append({
            "id": c["id"], "family": FAMILY[c["kind"]], "kind": c["kind"], "basis": "mechanical",
            "citation": c["citation"], "provision_id": c["provision_id"], "official_url": BASE_URL,
            "words": t.get("words") or c["words"], "target_citation": c.get("target_citation"),
            "explanation": t.get("why") or c["explanation"], "severity": t.get("sev") or "low",
            "source": "mechanical check + reading", "recommendation": FIX.get(c["kind"], ""),
        })

    # 2. skaitymas: pirmas skaitymas (data/reading/faults) + antras paneigimo skaitymas (data/reading/verdicts)
    second = {}
    for f in glob.glob(str(ROOT / "data" / "reading" / "verdicts" / "*.jsonl")):
        for d in jl(f):
            second[d["fid"]] = d
    for f in sorted(glob.glob(str(ROOT / "data" / "reading" / "faults" / "*.jsonl"))):
        for d in jl(f):
            s = second.get(d["fid"])
            if not s:
                continue
            rec = {
                "id": sha("reading", d["fid"], d["id"], d["q"]), "family": FAMILY.get(d["type"], "logic"),
                "kind": d["type"], "basis": "reading", "citation": cite(d["id"]), "provision_id": d["id"],
                "official_url": BASE_URL, "words": d["q"], "target_citation": cite(d.get("related_id")),
                "target_words": d.get("q2"),
                "explanation": s["why"] if s["v"] != "rejected" else d["why"],
                "first_reading": d["why"], "severity": s.get("sev") or d.get("sev"),
                "source": "first reading, second reading " + s["v"], "verdict": s["v"], "fid": d["fid"],
                "recommendation": FIX.get(d["type"], ""),
            }
            if s["v"] == "confirmed":
                faults.append(rec)
            elif s["v"] == "doubtful":
                doubtful.append(rec)
            else:
                rejected.append({**rec, "why": s["why"]})

    RES.mkdir(exist_ok=True)
    (RES / "by-family").mkdir(exist_ok=True)
    order = {"high": 0, "medium": 1, "low": 2}
    faults.sort(key=lambda r: (r["family"], order.get(r["severity"], 3), r["provision_id"]))
    with (RES / "faults.jsonl").open("w", encoding="utf-8") as f:
        for r in faults:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    cols = ["id", "family", "kind", "basis", "citation", "provision_id", "official_url", "words",
            "target_citation", "explanation", "severity", "source", "recommendation"]
    with (RES / "faults.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(faults)
    byfam = defaultdict(list)
    for r in faults:
        byfam[r["family"]].append(r)
    for fam, rs in byfam.items():
        with (RES / "by-family" / f"{fam}.jsonl").open("w", encoding="utf-8") as f:
            for r in rs:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with (RES / "doubtful.jsonl").open("w", encoding="utf-8") as f:
        for r in doubtful:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with (ROOT / "data" / "rejected.jsonl").open("w", encoding="utf-8") as f:
        for r in rejected:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    stats = json.loads((RES / "mechanical-stats.json").read_text(encoding="utf-8")) if (RES / "mechanical-stats.json").exists() else {}
    summary = {
        "act": "Lietuvos Respublikos darbo kodeksas, XII-2603, suvestinė redakcija nuo 2027-01-01",
        "faults": len(faults), "doubtful": len(doubtful), "rejected": len(rejected),
        "by_family_kind": dict(Counter(f"{r['family']}/{r['kind']}" for r in faults)),
        "by_basis": dict(Counter(r["basis"] for r in faults)),
        "coverage": stats,
    }
    (RES / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    # 3. rekomendacijų sąrašas
    L = ["# Rekomendacijų sąrašas: Darbo kodeksas (XII-2603)", "",
         f"Radiniai sugrupuoti pagal šeimą. Patvirtinta: {len(faults)}. Abejotini (neįskaičiuoti): {len(doubtful)}. "
         f"Atmesti: {len(rejected)}. Kiekvienas radinys cituoja tikrus žodžius iš teksto ir nurodo oficialų šaltinį. "
         "Tai teksto vidinės nuoseklumo patikros radiniai, ne teisinė išvada: kurioje vietoje pataisa tikrai reikalinga, "
         "sprendžia teisininkas. Citatose ilgesnis brūkšnys pakeistas trumpu; tikri žodžiai yra `results/faults.jsonl`.", ""]
    n = 0
    for fam in ["reference", "numbering", "wording", "logic", "outdated"]:
        rs = byfam.get(fam)
        if not rs:
            continue
        L += [f"## {FAMILY_LT[fam]} ({len(rs)})", ""]
        for r in rs:
            n += 1
            L.append(f"### {n}. {r['citation']}: {KIND_LT.get(r['kind'], r['kind'])} (svarba {SEV_LT.get(r['severity'], r['severity'])}, {BASIS_LT.get(r['basis'], r['basis'])})")
            L.append("")
            L.append(f"**Žodžiai:** „{dash(r['words'])}“")
            if r.get("target_citation"):
                tw = f" „{dash(r['target_words'])}“" if r.get("target_words") else ""
                L.append(f"**Susijusi nuostata:** {r['target_citation']}{tw}")
            L.append(f"**Kas negerai:** {dash(r['explanation'])}")
            L.append(f"**Rekomendacija:** {r['recommendation']}")
            L.append(f"**Šaltinis:** [{r['citation']}]({r['official_url']})")
            L.append("")
    if doubtful:
        L += ["## Abejotini (neįskaičiuoti)", "",
              "Tekstas leidžia ir kitokį skaitymą, todėl į pagrindinį sąrašą neįtraukti.", ""]
        for r in doubtful:
            L.append(f"- {r['citation']} ({KIND_LT.get(r['kind'], r['kind'])}): {dash(r['explanation'])}")
        L.append("")
    (RES / "recommendations.md").write_text("\n".join(L), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
