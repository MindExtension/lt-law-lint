# Radinių lentelių stulpeliai

Viena eilutė vienam radiniui, tie patys stulpeliai `faults.jsonl`, `faults.csv` ir `by-family/*`.

| Stulpelis | Ką rodo |
|---|---|
| `id` | radinio id (SHA-1 pirmi 12 simbolių) |
| `family` | `reference` (nuorodos), `numbering` (numeracija), `wording` (žodžiai, skyryba), `logic` (logika), `outdated` (pasenę; kol kas nenaudojama) |
| `kind` | tipas šeimoje: `dangling-ref`, `duplicate-designation`, `designation-gap`, `article-gap`, `unbalanced-parens`, `drafting-error`, `contradiction`, `numeric-inconsistency`, `circular`, `conflicting-definition`, `impossible-condition`, `undefined-term`, `gap`, `wrong-reference` |
| `basis` | `mechanical` (rado mechaninė patikra, žmogus patvirtino pagal tekstą) arba `reading` (rado skaitymas ir patvirtino antras skaitymas) |
| `citation` | nuostata, kaip ją cituoja žmogus (pvz. DK 138 str. 1 d.) |
| `provision_id` | nuostatos id repe (pvz. dk/138/1; 72¹ ženklinamas `72^1`) |
| `official_url` | Kodeksas oficialiame e-TAR |
| `words` | tikri žodžiai, kuriais radinys remiasi, kaip tekste |
| `target_citation` | kita nuostata, jei yra (susijusi taisyklė ar nuoroda) |
| `explanation` | kas negerai, vienu sakiniu |
| `severity` | `high`, `medium`, `low` |
| `source` | iš kur radinys ir koks antro skaitymo verdiktas |
| `recommendation` | trumpa taisymo kryptis |

`results/doubtful.jsonl`: radiniai, kuriuos antras skaitymas vertino kaip abejotinus; į suvestinę neįskaičiuoti.
`data/rejected.jsonl`: atmesti kandidatai ir radiniai su priežastimi.
`data/triage.jsonl`: žmogaus verdiktai mechaniniams kandidatams (`fault` arba `intended`).

Skaitymo laukai (`data/reading/*.jsonl`): `fid`, `id`, `related_id`, `type`, `q`, `q2`, `why`, `sev`; antro skaitymo: `fid`, `v` (`confirmed`, `rejected`, `doubtful`), `why`, `evidence_id`, `evidence_q`, `sev`.
