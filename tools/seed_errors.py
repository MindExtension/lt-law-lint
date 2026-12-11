#!/usr/bin/env python3
"""Praleidimų matavimas: į tikrą dalį įterpia žinomas klaidas ir parodo, kiek jų skaitytojas suranda.

  python3 tools/seed_errors.py make 03     # data/seeded/S1.md + data/seeded/truth.json
  python3 tools/seed_errors.py score <skaitytojo_atsakymas.jsonl>

Įterpiamos klaidos (deterministiškai, seed 7): neuždarytas skliaustas, nuoroda į neegzistuojančią dalį, pasikartojantis
žodis, skaičius nesutampantis su savo žodžiais, prieštaraujantis sakinys, neįmanoma sąlyga. Aptikimo dažnis yra
skaitytojo pastebėjimo apatinė riba: įterptos klaidos grubesnės už tikras, todėl tikrą dažnį rodo ne visiškai.
"""
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED = ROOT / "data" / "seeded"
RE_LINE = re.compile(r"^\[(?P<id>[^\]]+)\]\s(?P<t>.*)$")

MANUAL = [  # (id, ieškoma, pakeitimas, tipas)
    ("dk/51/5", "prieš dešimt darbo dienų", "prieš dešimt (5) darbo dienų", "numeric-inconsistency"),
    ("dk/50/1", "prieš tris darbo dienas", "prieš tris (5) darbo dienas", "numeric-inconsistency"),
    ("dk/42/3", "Darbo sutartis įsigalioja darbuotojui pradėjus dirbti.",
     "Darbo sutartis įsigalioja darbuotojui pradėjus dirbti. Darbo sutartis įsigalioja jos pasirašymo dieną, "
     "nepriklausomai nuo to, ar darbuotojas pradėjo dirbti.", "contradiction"),
    ("dk/50/2", "pasibaigia kitą dieną, kai", "pasibaigia kitą dieną, kai", "contradiction"),  # papildoma žemiau
]
APPEND = [  # (id, pridedamas sakinys, tipas)
    ("dk/50/2", " Sustabdymas pasibaigia tik praėjus mėnesiui nuo atšaukimo, o ne kitą dieną.", "contradiction"),
    ("dk/45/2", " Ši dalis taikoma tik darbuotojui, kuris nėra darbuotojas.", "impossible-condition"),
]


def load(slice_name):
    lines = (ROOT / "data" / "slices" / f"{slice_name}.md").read_text(encoding="utf-8").split("\n")
    return lines


def make(slice_name):
    rng = random.Random(7)
    lines = load(slice_name)
    idx = {}
    for i, l in enumerate(lines):
        m = RE_LINE.match(l)
        if m:
            idx[m["id"]] = i
    text = {k: RE_LINE.match(lines[i])["t"] for k, i in idx.items()}
    truth = []

    def put(pid, new, typ, orig_hint):
        lines[idx[pid]] = f"[{pid}] {new}"
        truth.append({"id": pid, "type": typ, "hint": orig_hint})
        text[pid] = new

    done = set()
    # 1. neuždaryti skliaustai
    cands = [k for k, t in text.items() if t.count("(") == t.count(")") >= 1 and k not in done]
    for pid in rng.sample(sorted(cands), 3):
        t = text[pid]
        j = t.rfind(")")
        put(pid, t[:j] + t[j + 1:], "drafting-error", "neuždarytas skliaustas")
        done.add(pid)
    # 2. neegzistuojanti dalis
    cands = [k for k, t in text.items() if re.search(r"šio straipsnio \d+ dal", t) and k not in done]
    n = 0
    for pid in sorted(cands):
        if n == 2:
            break
        m = re.search(r"šio straipsnio (\d+) dal", text[pid])
        art = pid.split("/")[1]
        if any(k.startswith(f"dk/{art}/9") for k in text):
            continue
        put(pid, text[pid][:m.start(1)] + "9" + text[pid][m.end(1):], "wrong-reference", "nuoroda į 9 dalį")
        done.add(pid)
        n += 1
    # 3. pasikartojantis žodis
    n = 0
    manual_ids = {m[0] for m in MANUAL} | {a[0] for a in APPEND}
    for pid in rng.sample(sorted(k for k in text if k not in done and k not in manual_ids and "darbdavys " in text[k]), 2):
        put(pid, text[pid].replace("darbdavys ", "darbdavys darbdavys ", 1), "drafting-error", "pasikartojantis žodis")
        done.add(pid)
    # 4. rankiniai
    for pid, a, b, typ in MANUAL[:3]:
        if pid in text and a in text[pid]:
            put(pid, text[pid].replace(a, b, 1), typ, b)
            done.add(pid)
    for pid, add, typ in APPEND:
        if pid in text:
            put(pid, text[pid] + add, typ, add.strip())
    SEED.mkdir(parents=True, exist_ok=True)
    lines[0] = "# Darbo kodeksas, dalis S1 (bandomoji, su įterptomis klaidomis)"
    (SEED / "S1.md").write_text("\n".join(lines), encoding="utf-8")
    ids = [k for k in idx]
    (SEED / "truth.json").write_text(json.dumps({"slice": slice_name, "ids": ids, "truth": truth},
                                                ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"įterpta {len(truth)} klaidų į {len(ids)} nuostatų: ", [(t['id'], t['type']) for t in truth])


def score(path):
    T = json.loads((SEED / "truth.json").read_text(encoding="utf-8"))
    lines = [json.loads(l) for l in Path(path).open(encoding="utf-8") if l.strip()]
    head, found = lines[0], lines[1:]
    cov = set(head.get("read_ids", []))
    missing = sorted(set(T["ids"]) - cov)
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from mech_checks import text_checks
    S = {}
    for l in (SEED / "S1.md").read_text(encoding="utf-8").split("\n"):
        m = RE_LINE.match(l)
        if m:
            S[m["id"]] = m["t"]
    hit, by_llm, by_mech = [], 0, 0
    for t in T["truth"]:
        f = [d for d in found if d.get("id") == t["id"] or d.get("related_id") == t["id"]]
        mech = [k for k, _, _ in text_checks(S.get(t["id"], ""))]
        by_llm += bool(f)
        by_mech += bool(mech)
        hit.append((t["id"], t["type"], bool(f) or bool(mech), [d.get("type") for d in f] + ["mech:" + k for k in mech]))
    print(f"DI skaitytojas: {by_llm}/{len(hit)}; mechaninė patikra: {by_mech}/{len(hit)}")
    caught = sum(1 for h in hit if h[2])
    inj = {t["id"] for t in T["truth"]}
    fp = [d for d in found if d.get("id") not in inj and d.get("related_id") not in inj]
    print(f"aprėptis: {len(cov)}/{len(T['ids'])} nuostatų, trūksta {len(missing)}")
    print(f"kartu aptikta {caught}/{len(hit)} įterptų klaidų ({round(100 * caught / len(hit))} %)")
    for h in hit:
        print(" ", "OK  " if h[2] else "MISS", h[0], h[1], "->", h[3])
    print(f"kiti radiniai (ne įterptose vietose): {len(fp)}", [(d.get('id'), d.get('type')) for d in fp])


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["make"]:
        make(a[1])
    elif a[:1] == ["score"]:
        score(a[1])
    else:
        sys.exit(__doc__)
