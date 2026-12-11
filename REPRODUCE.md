# Kaip atkurti rezultatus

Reikia tik Python 3.10+ (be papildomų paketų). Skaitymo žingsniams (3 ir 4) reikia DI skaitytojo; jų atsakymai jau yra `data/reading/`, todėl 1, 2 ir 5 žingsnių pakanka rezultatams perskaičiuoti.

## 1. Šaltinio tekstas

`data/source/XII-2603.txt` jau yra repe (CC BY 4.0). Jei norite atsisiųsti iš naujo iš e-TAR atvirų duomenų:

```bash
python3 tools/fetch_tar_dump.py data/dump/galiojantys.jsonl     # ~25 min, ~6 GB, paliekami tik galiojantys aktai
python3 tools/extract_act.py data/dump/galiojantys.jsonl f6d686707e7011e6b969d7ae07280e89 XII-2603
```

Šaltinis: https://data.gov.lt/datasets/2613/. Rinkinys atnaujinamas, todėl naujesnė redakcija gali skirtis.

## 2. Nuostatos, mechaninė patikra, dalijimas, registras

```bash
python3 tools/parse_code.py        # data/provisions.jsonl
python3 tools/mech_checks.py       # data/candidates.jsonl, results/mechanical-stats.json
python3 tools/make_slices.py       # data/slices/NN.md + manifest.json
python3 tools/definitions.py       # data/slices/D1.md (apibrėžimų dalis)
python3 tools/audit_sample.py      # data/slices/A1.md (atsitiktinė kontrolė)
python3 tools/coverage.py init     # data/coverage.jsonl
```

Šių komandų eilės tvarka svarbi: `make_slices.py` perrašo manifestą, o `definitions.py` ir `audit_sample.py` prie jo prideda D1 ir A1.

## 3. Skaitymas (DI)

Kiekvienai dalyje NN skaitytojas vykdo `tools/prompts/reader-faults.md` (klaidos), `reader-assess.md` (vertinimas) ir, D1 daliai, `reader-definitions.md`. Atsakymus įrašo į `data/reading/raw/`. Tada kiekvieną atsakymą priima tikrintuvas, kuris atmeta atsakymą, jei trūksta nors vienos nuostatos ar citata nerasta tekste:

```bash
python3 tools/coverage.py ingest-faults NN data/reading/raw/faults-NN.jsonl
python3 tools/coverage.py ingest-assess NN data/reading/raw/assess-NN.jsonl
```

Žali vertinimo skaitymų failai (`data/reading/assess/`, `data/reading/raw/assess-*.jsonl`) viešame repe neskelbiami, todėl `build_assess.py` perskaičiuoti galima tik juos turint; skelbiamos `results/assessment.*` lentelės.

## 4. Antras (priešiškas) skaitymas

Radinius paneigti bando kitas skaitytojas pagal `tools/prompts/verifier.md`; atsakymus priima:

```bash
python3 tools/coverage.py ingest-verdicts-batch data/reading/raw/verdicts-A.jsonl
python3 tools/coverage.py report --strict      # nutrūksta, jei aprėptis nepilna
```

## 5. Rezultatai ir testai

```bash
python3 tools/build_results.py     # results/faults.*, recommendations.md, data/rejected.jsonl
python3 tools/build_assess.py      # results/assessment.*, private/circumventable.* (neviešas)
python3 -m unittest discover -s tests -v
```

## Praleidimų matavimas

```bash
python3 tools/seed_errors.py make 03                       # data/seeded/S1.md, truth.json
# skaitytojas perskaito data/seeded/S1.md pagal reader-faults.md
python3 tools/seed_errors.py score data/reading/raw/seed-S1.jsonl
```
