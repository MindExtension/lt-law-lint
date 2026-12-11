#!/usr/bin/env python3
"""Aprėpties registras: įrodo, kad kiekviena nuostata perskaityta, ir tikrina skaitytojų atsakymus.

Komandos:
  init                              sukuria data/coverage.jsonl iš manifesto (išlaiko jau įrašytas būsenas)
  ingest-faults  <dalis> <failas>   patikrina ir priima klaidų skaitymą (nutrūksta, jei kas nors blogai)
  ingest-verdicts <dalis> <failas>  patikrina ir priima antrą (paneigimo) skaitymą
  ingest-verdicts-batch <failas>    tas pats, bet failas gali apimti kelių dalių radinius
  ingest-assess  <dalis> <failas>   patikrina ir priima vertinimo skaitymą (silpna / stipri / apeinama)
  report [--strict]                 aprėpties suvestinė; --strict grąžina klaidą, jei bent viena nuostata neperskaityta

Skaitytojo atsakymo formatas (JSON Lines):
  1 eilutė:  {"slice": "01", "read_ids": ["dk/1/1", ...]}   visos dalies nuostatos, nė viena nepraleista
  toliau:    po vieną radinį ar vertinimą (laukai žemiau)

Registras negarantuoja, kad skaitytojas nieko nepraleido skaitydamas; jis garantuoja, kad nė viena nuostata
nelieka be atsakymo, ir kad kiekviena cituota frazė tikrai yra tekste. Praleidimų dažnį matuoja
tools/seed_errors.py ir atsitiktinė patikra.
"""
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "data" / "coverage.jsonl"
FAULT_TYPES = {"contradiction", "numeric-inconsistency", "circular", "conflicting-definition",
               "impossible-condition", "undefined-term", "gap", "wrong-reference", "drafting-error"}
SEV = {"high", "medium", "low"}
VERDICTS = {"confirmed", "rejected", "doubtful"}
FLAGS = {"weak", "strong", "circumventable", "asymmetry", "notable"}


def norm(s):
    s = (s or "").replace("\xa0", " ").replace("“", '"').replace("„", '"').replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", s).strip().lower()


def jl(p):
    p = Path(p)
    return [json.loads(l) for l in p.open(encoding="utf-8") if l.strip()] if p.exists() else []


def load():
    man = json.loads((ROOT / "data" / "slices" / "manifest.json").read_text(encoding="utf-8"))
    prov = {r["id"]: r for r in jl(ROOT / "data" / "provisions.jsonl")}
    return man, prov


def prompt_sha(name):
    f = ROOT / "tools" / "prompts" / name
    return hashlib.sha1(f.read_bytes()).hexdigest()[:10] if f.exists() else "no-prompt"


def save_ledger(rows):
    LEDGER.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")


def cmd_init():
    man, _ = load()
    old = {r["id"]: r for r in jl(LEDGER)}
    rows = []
    for sl, v in man["slices"].items():
        if sl.startswith(("D", "A")):
            continue  # D1: sąvokų palyginimas, A1: atsitiktinė kontrolė; ne registro dalys
        for i in v["ids"]:
            rows.append(old.get(i) or {"id": i, "slice": sl, "status": "in-scope",
                                       "faults": "pending", "assess": "pending"})
    for i, why in man["excluded"]:
        rows.append({"id": i, "slice": None, "status": "excluded", "reason": why})
    save_ledger(rows)
    print(f"registras: {len(rows)} eilučių")


def read_answer(sl, path, man):
    lines = jl(path)
    if not lines or "read_ids" not in lines[0]:
        return None, ["pirma eilutė turi būti {\"slice\":..., \"read_ids\": [...]}"]
    head, body = lines[0], lines[1:]
    problems = []
    want = set(man["slices"][sl]["ids"])
    got = head["read_ids"]
    if head.get("slice") != sl:
        problems.append(f"slice laukas {head.get('slice')!r}, laukta {sl!r}")
    miss = sorted(want - set(got))
    extra = sorted(set(got) - want)
    dup = sorted({x for x in got if got.count(x) > 1})
    if miss:
        problems.append(f"neperskaityta {len(miss)} nuostatų: {miss[:8]}")
    if extra:
        problems.append(f"nežinomų id: {extra[:8]}")
    if dup:
        problems.append(f"pasikartoja id: {dup[:8]}")
    return body, problems


def check_quote(q, pid, prov, problems, tag, also=None):
    if not q:
        return
    hay = norm(prov[pid]["text"]) if pid in prov else ""
    if also and also in prov:
        hay += " " + norm(prov[also]["text"])
    if norm(q) not in hay:
        problems.append(f"{tag}: citata nerasta tekste ({pid}): {q[:70]!r}")


def ingest(kind, sl, path):
    man, prov = load()
    if sl not in man["slices"]:
        sys.exit(f"nėra dalies {sl}")
    if kind == "verdicts":
        body, problems = jl(path), []  # paneigimo atsakymas neturi read_ids antraštės
    else:
        body, problems = read_answer(sl, path, man)
    out_rows = []
    if body is not None and kind != "verdicts":
        ids = set(man["slices"][sl]["ids"])
        seen = set()
        for d in body:
            fid = d.get("fid") or d.get("aid") or "?"
            if fid in seen:
                problems.append(f"{fid}: pasikartojantis fid")
            seen.add(fid)
            if d.get("id") not in ids:
                problems.append(f"{fid}: id {d.get('id')!r} nėra šioje dalyje")
                continue
            if d.get("related_id") and d["related_id"] not in prov:
                problems.append(f"{fid}: related_id {d['related_id']!r} nežinomas")
            if kind == "faults":
                if d.get("type") not in FAULT_TYPES:
                    problems.append(f"{fid}: neleistinas type {d.get('type')!r}")
                if d.get("sev") not in SEV:
                    problems.append(f"{fid}: neleistinas sev {d.get('sev')!r}")
                if not d.get("q") or not d.get("why"):
                    problems.append(f"{fid}: trūksta q ar why")
                check_quote(d.get("q"), d["id"], prov, problems, fid)
                check_quote(d.get("q2"), d.get("related_id") or d["id"], prov, problems, fid, also=d["id"])
            elif kind == "assess":
                if d.get("flag") not in FLAGS:
                    problems.append(f"{fid}: neleistinas flag {d.get('flag')!r}")
                if not d.get("q") or not d.get("why") or not d.get("criterion"):
                    problems.append(f"{fid}: trūksta q, why ar criterion")
                check_quote(d.get("q"), d["id"], prov, problems, fid)
                if d.get("flag") == "asymmetry" and not d.get("q2"):
                    problems.append(f"{fid}: asymmetry privalo cituoti abi vietas (q ir q2)")
                check_quote(d.get("q2"), d.get("related_id") or d["id"], prov, problems, fid, also=d["id"])
            elif kind == "verdicts":
                pass
            d["fid"] = f"{sl}-{fid}" if not str(fid).startswith(sl + "-") else fid
            out_rows.append(d)
    if kind == "verdicts":
        out_rows, problems2 = check_verdicts(sl, body or [], prov)
        problems += problems2
    if problems:
        print(f"ATMESTA ({len(problems)} problemų):")
        for p in problems[:25]:
            print(" -", p)
        sys.exit(1)
    sub = {"faults": "faults", "assess": "assess", "verdicts": "verdicts"}[kind]
    outdir = ROOT / "data" / "reading" / sub
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / f"{sl}.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in out_rows) +
                                        ("\n" if out_rows else ""), encoding="utf-8")
    if kind in ("faults", "assess"):
        led = jl(LEDGER)
        sha = prompt_sha("reader-faults.md" if kind == "faults" else "reader-assess.md")
        for r in led:
            if r.get("slice") == sl and r["status"] == "in-scope":
                r[kind] = "done"
                r[f"{kind}_at"] = str(date.today())
                r[f"{kind}_prompt"] = sha
        save_ledger(led)
    print(f"priimta: dalis {sl}, {kind}, {len(out_rows)} įrašų")


def check_verdicts(sl, body, prov):
    problems, out = [], []
    firsts = {d["fid"]: d for d in jl(ROOT / "data" / "reading" / "faults" / f"{sl}.jsonl")}
    seen = set()
    for d in body:
        fid = d.get("fid")
        key = fid if fid in firsts else f"{sl}-{fid}"
        if key not in firsts:
            problems.append(f"{fid}: tokio radinio nėra")
            continue
        if d.get("v") not in VERDICTS:
            problems.append(f"{fid}: neleistinas v {d.get('v')!r}")
        if d.get("evidence_q"):
            check_quote(d["evidence_q"], d.get("evidence_id"), prov, problems, fid)
        seen.add(key)
        d["fid"] = key
        out.append(d)
    miss = sorted(set(firsts) - seen)
    if miss:
        problems.append(f"nepatikrinti radiniai: {miss}")
    return out, problems


def cmd_report(strict):
    led = jl(LEDGER)
    scope = [r for r in led if r["status"] == "in-scope"]
    n = len(scope)
    done = sum(1 for r in scope if r.get("faults") == "done")
    asd = sum(1 for r in scope if r.get("assess") == "done")
    rep = {"nuostatų_registre": len(led), "skaitomų": n, "neskaitomų": len(led) - n,
           "klaidų_skaitymas_atliktas": done, "vertinimo_skaitymas_atliktas": asd,
           "klaidų_aprėptis_proc": round(100 * done / n, 1) if n else 0,
           "vertinimo_aprėptis_proc": round(100 * asd / n, 1) if n else 0,
           "pagal_dalis": {}}
    for r in scope:
        s = rep["pagal_dalis"].setdefault(r["slice"], {"viso": 0, "klaidos": 0, "vertinimas": 0})
        s["viso"] += 1
        s["klaidos"] += r.get("faults") == "done"
        s["vertinimas"] += r.get("assess") == "done"
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "coverage.json").write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in rep.items() if k != "pagal_dalis"}, ensure_ascii=False, indent=1))
    if strict and done != n:
        print(f"NEPILNA APRĖPTIS: {n - done} nuostatų be klaidų skaitymo")
        sys.exit(1)


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == "init":
        cmd_init()
    elif a[0] == "ingest-faults":
        ingest("faults", a[1], a[2])
    elif a[0] == "ingest-verdicts":
        ingest("verdicts", a[1], a[2])
    elif a[0] == "ingest-verdicts-batch":
        # vienas paneigimo failas gali apimti kelių dalių radinius: skaidome pagal fid priešdėlį
        by = {}
        for d in jl(a[1]):
            by.setdefault(str(d["fid"]).split("-")[0], []).append(d)
        for sl, ds in sorted(by.items()):
            part = ROOT / "data" / "reading" / "raw" / f"verdicts-{sl}.jsonl"
            part.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in ds) + "\n", encoding="utf-8")
            ingest("verdicts", sl, part)
    elif a[0] == "ingest-assess":
        ingest("assess", a[1], a[2])
    elif a[0] == "report":
        cmd_report("--strict" in a)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
