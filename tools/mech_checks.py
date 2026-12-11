#!/usr/bin/env python3
"""Mechaniniai Darbo kodekso patikrinimai (be DI): ieško kandidatų.

Įvestis:  data/provisions.jsonl   (tools/parse_code.py)
Išvestis: data/candidates.jsonl   (kandidatai; ne radiniai, juos dar peržiūri žmogus)

Patikrinimai:
  dangling-ref        nuoroda į straipsnį ar jo dalį, kurios Kodekse nėra
  duplicate-designation   dvi vieno straipsnio dalys su tuo pačiu numeriu
  designation-gap     straipsnio dalių numeracijoje praleistas numeris
  article-gap         straipsnių numeracijoje praleistas numeris
  unbalanced-parens   neuždaryti ar neatidaryti skliaustai
  unbalanced-quotes   nelyginis kabučių skaičius

Tai kandidatai, ne išvados: praleistas numeris dažnai reiškia, kad dalis tiesiog
nebegalioja. Kiekvieną grupę peržiūri žmogus ir įrašo verdiktą (žr. results/).
"""
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROV = ROOT / "data" / "provisions.jsonl"
OUT = ROOT / "data" / "candidates.jsonl"
BASE_URL = "https://www.e-tar.lt/portal/lt/legalAct/f6d686707e7011e6b969d7ae07280e89/asr"

# nuorodos į kitus teisės aktus, ne į patį Kodeksą
EXTERNAL = re.compile(
    r"įstatym|Nr\.|direktyv|reglament|konvencij|Civilinio|Baudžiamojo|proceso|"
    r"Administracinių|Mokesčių|Konstitucij|nutarim|potvarki|sutarties Nr|Europos Sąjungos",
    re.I,
)
ART = r"(?P<n>\d+(?:\s?\^\d)?)\s+straipsn(?:io|į|yje|iui|is|iai|ių)"
DAL = r"(?:\s+(?P<m>\d+)\s+dal(?:ies|yje|į|is|iai))?"
RE_REF = re.compile(ART + DAL)
RE_SELF = re.compile(r"šio straipsnio\s+(?P<m>\d+)\s+dal(?:ies|yje|į|is|iai|ys)")


RE_REPEAT = re.compile(r"\b([A-Za-ząčęėįšųūžĄČĘĖĮŠŲŪŽ]{3,})\s+\1\b", re.I)
REPEAT_OK = {"ne", "tik", "bei", "ar", "tuo", "kai"}  # teisėti pasikartojimai neieškomi (trumpi žodžiai)


def text_checks(txt):
    """Grąžina [(kind, words, explanation)] pagal vieną nuostatos tekstą (be kontekstų)."""
    out = []
    clean = LIST_MARK.sub("", txt)
    if clean.count("(") != clean.count(")"):
        out.append(("unbalanced-parens", clean[:200],
                    f"skliaustų neatitikimas: {clean.count('(')} atidaromi, {clean.count(')')} uždaromi"))
    for m in RE_REPEAT.finditer(txt):
        if m.group(1).lower() not in REPEAT_OK:
            out.append(("repeated-word", txt[max(0, m.start() - 30):m.end() + 30],
                        f"pasikartoja žodis „{m.group(1)}“"))
    return out


RE_LIST_ART = re.compile(r"(?P<nums>\d+(?:\s*(?:,|ir|bei|ar|[-–])\s*\d+)+)\s+straipsn(?:iuose|ių|iams|iais|iai)")
RE_LIST_PART = re.compile(
    r"(?:(?P<art>\d+(?:\s?\^\d)?)\s+straipsn(?:io|yje)\s+|šio straipsnio\s+)"
    r"(?P<nums>\d+(?:\s*(?:,|ir|bei|ar|[-–])\s*\d+)+)\s+dal(?:yse|ių|ims|is)")


def expand(nums):
    """'6-11' -> 6..11; '14, 15 ir 16' -> 14,15,16."""
    out, toks = [], re.split(r"\s*(,|ir|bei|ar)\s*", nums)
    for t in toks:
        if re.fullmatch(r"\d+\s*[-–]\s*\d+", t):
            a, b = [int(x) for x in re.split(r"\s*[-–]\s*", t)]
            out += list(range(a, b + 1)) if 0 < b - a < 60 else [a, b]
        elif re.fullmatch(r"\d+", t):
            out.append(int(t))
    return out


def cid(*parts):
    return hashlib.sha1("|".join(map(str, parts)).encode()).hexdigest()[:12]


SUP = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")


def sup(x):
    """'72^1' -> '72¹'."""
    x = str(x)
    return re.sub(r"\^(\d+)", lambda m: m.group(1).translate(SUP), x)


def label(r):
    if r["straipsnis"] == "priedas":
        return "DK priedas"
    return f"DK {sup(r['straipsnis'])} str." + (f" {sup(r['dalis'])} d." if r["dalis"] else "")


def has_part(parts, a, m):
    labs = parts.get(a, set())
    return m in labs or m in {l.replace("^", "") for l in labs}


LIST_MARK = re.compile(r"(?:^|(?<=[\s;:]))(?:\d+|[a-ząčęėįšųūž])\)(?=\s)")


def main():
    rows = [json.loads(l) for l in PROV.open(encoding="utf-8")]
    parts = defaultdict(set)
    art_order = []
    for r in rows:
        if r["straipsnis"] not in art_order:
            art_order.append(r["straipsnis"])
        if r["dalis"]:
            parts[r["straipsnis"]].add(str(r["dalis"]))
    arts = set(art_order)

    cands = []
    stats = {"nuostatos": len(rows), "straipsniai": len(art_order), "nuorodos_patikrintos": 0, "nuorodos_i_kitus_aktus": 0, "nuorodu_sarasai": 0}

    def add(r, kind, family, words, expl, target=None, check=None):
        cands.append({
            "id": cid(kind, r["id"], words, target),
            "family": family, "kind": kind, "basis": "mechanical",
            "citation": label(r), "provision_id": r["id"],
            "official_url": BASE_URL,
            "words": words[:300], "target_citation": target,
            "explanation": expl, "source": check or kind,
        })

    for r in rows:
        if r["straipsnis"] == "priedas":
            continue
        txt = r["text"]
        # 1. nuorodos
        for m in RE_REF.finditer(txt):
            ctx = txt[max(0, m.start() - 90):m.start()]
            if EXTERNAL.search(ctx):
                stats["nuorodos_i_kitus_aktus"] += 1
                continue
            stats["nuorodos_patikrintos"] += 1
            n = m.group("n").replace(" ", "")
            n = n.replace("^", "^")
            tgt = n if "^" in n else str(int(n))
            if tgt not in arts:
                # galbūt sulipęs viršutinis indeksas (72¹ -> 721)
                alt = next((a for a in arts if a.replace("^", "") == tgt), None)
                if alt:
                    tgt = alt
            if tgt not in arts:
                add(r, "dangling-ref", "reference", txt[max(0, m.start() - 30):m.end() + 20],
                    f"cituoja {tgt} straipsnį, kurio Kodekse nėra", f"DK {tgt} str.")
            elif m.group("m") and not has_part(parts, tgt, m.group("m")):
                add(r, "dangling-ref", "reference", txt[max(0, m.start() - 30):m.end() + 20],
                    f"cituoja {tgt} straipsnio {m.group('m')} dalį, kurios nėra",
                    f"DK {tgt} str. {m.group('m')} d.")
        for m in RE_SELF.finditer(txt):
            d = m.group("m")
            if not has_part(parts, r["straipsnis"], d):
                add(r, "dangling-ref", "reference", txt[max(0, m.start() - 20):m.end() + 20],
                    f"cituoja šio straipsnio {d} dalį, kurios straipsnyje nėra",
                    f"DK {r['straipsnis']} str. {d} d.")
        # 1b. nuorodų sąrašai ir intervalai: "14, 15 ir 16 straipsniuose", "6-11 dalyse", "N straipsnio 1, 2 ir 3 dalyse"
        for m in RE_LIST_ART.finditer(txt):
            if EXTERNAL.search(txt[max(0, m.start() - 90):m.start()]):
                continue
            stats["nuorodu_sarasai"] += 1
            for n in expand(m.group("nums")):
                tgt = str(n)
                if tgt not in arts:
                    add(r, "dangling-ref", "reference", txt[max(0, m.start() - 20):m.end() + 20],
                        f"sąraše ar intervale cituojamas {tgt} straipsnis, kurio Kodekse nėra", f"DK {tgt} str.")
        for m in RE_LIST_PART.finditer(txt):
            ctx = txt[max(0, m.start() - 90):m.start()]
            if EXTERNAL.search(ctx):
                continue
            art = m.group("art")
            tgt = r["straipsnis"] if art is None else art.replace(" ", "")
            if art is not None and tgt not in arts:
                continue  # straipsnio nebuvimą jau pagavo pagrindinė nuorodų patikra
            stats["nuorodu_sarasai"] += 1
            for n in expand(m.group("nums")):
                if not has_part(parts, tgt, str(n)):
                    add(r, "dangling-ref", "reference", txt[max(0, m.start() - 30):m.end() + 20],
                        f"sąraše ar intervale cituojama {tgt} straipsnio {n} dalis, kurios nėra",
                        f"DK {tgt} str. {n} d.")
        # 2. skliaustai ir kabutės
        for kind, words, expl in text_checks(txt):
            add(r, kind, "wording", words, expl)
        q = txt.count("„") + txt.count("“") + txt.count('"')
        if txt.count("„") != txt.count("“") and q:
            add(r, "unbalanced-quotes", "wording", txt[:200],
                f"kabučių neatitikimas: {txt.count('„')} atidaromos, {txt.count('“')} uždaromos")

    # 3. numeracija
    seen = defaultdict(list)
    for r in rows:
        if r["dalis"] and isinstance(r["dalis"], int) and r["straipsnis"] != "priedas":
            seen[r["straipsnis"]].append(r["dalis"])
    first = {}
    for r in rows:
        first.setdefault(r["straipsnis"], r)
    for a, nums in seen.items():
        r0 = first[a]
        dup = {n for n in nums if nums.count(n) > 1}
        for n in sorted(dup):
            add(r0, "duplicate-designation", "numbering", f"{n} dalis",
                f"straipsnyje dvi dalys su numeriu {n}")
        s = sorted(set(nums))
        gaps = [n for n in range(s[0], s[-1] + 1) if n not in s]
        if gaps:
            add(r0, "designation-gap", "numbering", f"dalys {s[0]}-{s[-1]}",
                f"praleisti dalių numeriai: {gaps}")
    nums = [a for a in art_order if "^" not in a and a != "priedas"]
    ints = [int(a) for a in nums]
    for x, y in zip(ints, ints[1:]):
        if y != x + 1:
            add(first[str(x)], "article-gap", "numbering", f"{x} -> {y}",
                f"praleisti straipsnių numeriai: {list(range(x + 1, y))}")

    with OUT.open("w", encoding="utf-8") as f:
        for c in cands:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    from collections import Counter
    print(len(cands), "kandidatų:", dict(Counter(c["kind"] for c in cands)))
    print(stats)
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "mechanical-stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
