#!/usr/bin/env python3
"""Suskaido Darbo kodekso (XII-2603) suvestinės redakcijos tekstą į nuostatas.

Įvestis:  data/source/XII-2603.txt  (e-TAR atvirų duomenų `tekstas_lt`)
Išvestis: data/provisions.jsonl     (po vieną eilutę kiekvienai straipsnio daliai)

Failą sudaro: 6 straipsnių patvirtinimo įstatymas, pats Darbo kodeksas, jo priedas
(ES teisės aktų sąrašas) ir pakeitimų istorija. Kodeksas prasideda ten, kur straipsnių
numeracija vėl grįžta į 1, ir baigiasi eilute "priedas".

Žinomi e-TAR teksto ypatumai, kuriuos skaitytuvas tvarko:
  * viršutinis indeksas sulipęs su skaičiumi: 72¹ -> "721", 2¹ -> "21";
  * po kiekvienos nuostatos eina pakeitimų istorijos eilutės ("Nr. XIV-..."), jas praleidžiame;
  * po istorijos eilučių tekstas tęsiasi, todėl istorijos režimas baigiasi nauja dalimi,
    punktu, straipsniu ar skyriumi.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "source" / "XII-2603.txt"
OUT = ROOT / "data" / "provisions.jsonl"

RE_ART = re.compile(r"^(\d+)\s+straipsnis\.\s*(.*)$")
RE_PART = re.compile(r"^(\d+)\.\s+(.*)$")
RE_POINT = re.compile(r"^(\d+|[a-ząčęėįšųūž])\)\s")
RE_SKYR = re.compile(r"^[IVXLC]+\s+SKYRIUS$")
RE_SKIRSN = re.compile(r"^[A-ZĄČĘĖĮŠŲŪŽ]+\s+SKIRSNIS$")
RE_HIST = re.compile(r"^(Straipsnio|Straipsnio dalies|Straipsnio punkto|Papildyta|Pakeista|Išdėstyta|"
                     r"Pripažinta|Neteko|Pakeitimai|Punkto|Dalies)\b[^.]*:$")
RE_AMEND = re.compile(r"^Nr\.\s")
RE_ANNEX = re.compile(r"^priedas$", re.I)


def load_lines():
    lines = [l.strip().replace("\xa0", " ") for l in SRC.read_text(encoding="utf-8").split("\n")]
    return [l for l in lines if l]


def detect_sup(order):
    """Grąžina {sulipęs_skaičius: 'p^k'}: n != p+1, prasideda p, ilgis +1, toliau p+1 (ar pabaiga)."""
    sup = {}
    for k in range(1, len(order)):
        prev, n = order[k - 1], order[k]
        nxt = order[k + 1] if k + 1 < len(order) else None
        if prev == 0 or n == prev + 1:
            continue
        if str(n).startswith(str(prev)) and len(str(n)) == len(str(prev)) + 1 and (nxt is None or nxt == prev + 1):
            sup[n] = f"{prev}^{str(n)[len(str(prev)):]}"
    return sup


def main():
    lines = load_lines()
    starts = [i for i, l in enumerate(lines) if RE_ART.match(l) and RE_ART.match(l).group(1) == "1"]
    if len(starts) < 2:
        sys.exit("nerastas antras '1 straipsnis': neaišku, kur prasideda Kodeksas")
    begin = starts[1]

    out = []
    skyrius = ""
    skirsnis = ""
    art = None
    in_hist = False
    cur = None

    def flush():
        nonlocal cur
        if cur:
            cur["text"] = " ".join(cur["text"]).strip()
            out.append(cur)
            cur = None

    i = begin
    while i < len(lines):
        l = lines[i]
        if RE_ANNEX.match(l):
            flush()
            art = "priedas"
            in_hist = False
            cur = {"id": "dk/priedas", "straipsnis": "priedas", "dalis": None, "skyrius": "PRIEDAS",
                   "pavadinimas": " ".join(lines[i + 1:i + 3]), "text": []}
            i += 3
            continue
        if RE_SKYR.match(l):
            flush()
            skyrius = f"{l} {lines[i + 1] if i + 1 < len(lines) else ''}"
            i += 2
            in_hist = False
            continue
        if RE_SKIRSN.match(l) and art != "priedas":
            flush()
            skirsnis = f"{l} {lines[i + 1] if i + 1 < len(lines) else ''}"
            i += 2
            in_hist = False
            continue
        m = RE_ART.match(l)
        if m and art != "priedas":
            flush()
            art = int(m.group(1))
            in_hist = False
            cur = {"id": "", "straipsnis": art, "dalis": None, "skyrius": skyrius, "skirsnis": skirsnis,
                   "pavadinimas": m.group(2), "text": []}
            i += 1
            continue
        if art is None:
            i += 1
            continue
        if RE_HIST.match(l) or RE_AMEND.match(l):
            in_hist = True
            i += 1
            continue
        mp = RE_PART.match(l)
        if in_hist and not (mp or RE_POINT.match(l)):
            i += 1
            continue
        if mp and not (art == "priedas" and False):
            in_hist = False
            flush()
            cur = {"id": "", "straipsnis": art, "dalis": int(mp.group(1)), "skyrius": skyrius, "skirsnis": skirsnis,
                   "pavadinimas": None, "text": [mp.group(2)]}
        else:
            in_hist = False
            if cur is None:
                cur = {"id": "", "straipsnis": art, "dalis": 0, "skyrius": skyrius, "skirsnis": skirsnis,
                       "pavadinimas": None, "text": []}
            cur["text"].append(l)
        i += 1
    flush()
    # išmetame tuščias straipsnio antraštės eilutes be teksto (jos turi tik pavadinimą)
    out = [r for r in out if r["text"] or r["pavadinimas"]]

    # straipsnių viršutiniai indeksai
    order = []
    for r in out:
        if isinstance(r["straipsnis"], int) and (not order or order[-1] != r["straipsnis"]):
            order.append(r["straipsnis"])
    asup = detect_sup(order)
    for r in out:
        if isinstance(r["straipsnis"], int):
            r["straipsnis"] = asup.get(r["straipsnis"], str(r["straipsnis"]))
        else:
            r["straipsnis"] = str(r["straipsnis"])

    # dalių viršutiniai indeksai kiekviename straipsnyje
    by = {}
    for r in out:
        if r["dalis"]:
            by.setdefault(r["straipsnis"], []).append(r["dalis"])
    psup = {a: detect_sup(nums) for a, nums in by.items()}
    for r in out:
        if r["dalis"]:
            lab = psup.get(r["straipsnis"], {}).get(r["dalis"], str(r["dalis"]))
            r["dalis"] = lab
        r["id"] = f"dk/{r['straipsnis']}" + ("" if r["dalis"] is None else f"/{r['dalis']}")

    with OUT.open("w", encoding="utf-8") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    arts = []
    for r in out:
        if r["straipsnis"] not in arts:
            arts.append(r["straipsnis"])
    nsup = sum(len(v) for v in psup.values())
    print(f"{len(out)} nuostatų, {len(arts)} straipsnių/skyrių; straipsnių indeksai: {asup}; dalių indeksai: {nsup}")


if __name__ == "__main__":
    main()
