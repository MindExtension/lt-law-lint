# lt-law-lint

Lietuvos teisės aktų vidinės nuoseklumo patikra. Tekstą tikriname kaip programos kodą: ar nuorodos veda į egzistuojančias nuostatas, ar numeracija vientisa, ar skaičiai sutampa, ar taisyklės nepriešina viena kitai. Radiniai skelbiami atviru formatu.

*English: a static check of Lithuanian legislation for internal consistency (dangling references, numbering, conflicting figures and rules), published as open data. First pass: the whole Labour Code, every provision read and accounted for.*

Idėja paimta iš [lexifina/lean-us-law](https://github.com/lexifina/lean-us-law) (JAV federalinė teisė, CC0). Čia ji pritaikyta Lietuvos teisei ir pradėta nuo vieno akto.

## Pirmas rezultatas: Darbo kodeksas

Aktas: Lietuvos Respublikos darbo kodeksas (XII-2603), suvestinė redakcija nuo 2027-01-01, iš Teisės aktų registro atvirų duomenų.

| | |
|---|---|
| Nuostatų (straipsnių dalių) | 1 263, iš jų skaitoma 1 017 (kitos yra tuščios antraštės ir ES direktyvų priedas) |
| Straipsnių | 257 (85-88 neteko galios; 72¹ atpažintas atskirai) |
| Klaidų skaitymo aprėptis | **100 %** (visos 1 017 nuostatų perskaitytos ir užregistruotos) |
| Mechaniškai patikrintos vidinės nuorodos | 113 (93 pavienės ir 20 sąrašų bei intervalų; dar 10 nuorodų į kitus aktus praleista) |
| **Patvirtinti radiniai** | **9** |
| Abejotini (neįskaičiuoti) | 6 |
| Atmesti antro skaitymo | 8 |

Radiniai: [results/recommendations.md](results/recommendations.md). Visos lentelės: [results/](results/). Atmesti radiniai ir jų priežastys: `data/rejected.jsonl`, kad matytųsi, ką patikrinome ir kodėl nelaikome klaida.

Radiniai pagal šeimą: nuorodos 1, žodžiai ir skyryba 6, logika 2. Tai nuoseklumo patikra vienos redakcijos ribose, ne teisinis vertinimas; paslėptų klaidų dalį matuojame žemiau.

### Vertinimo sluoksnis

Be klaidų ieškome ir silpnų, stiprių bei įdomių vietų ([results/assessment.md](results/assessment.md)): taisyklių, kurių taikymas priklauso nuo neapibrėžto vertinimo, aiškių ribų, nelygybės tarp panašioje padėtyje esančių šalių ir kitų įžvalgų. Tai 86 viešos žymos. **Tai vertinimas, ne klaida**: kiekvieną žymą pateikė vienas skaitymas, cituoti žodžiai patikrinti mašina, bet antro skaitymo žymos nepatvirtino. Dar 22 žymos apie vietas, kur apsaugą galima apeiti, kol kas laikomos neviešai, nes tokį sąrašą galima panaudoti prieš darbuotojus. Dėl tos pačios priežasties žali vertinimo skaitymų failai (`data/reading/assess/`) neskelbiami; skelbiamos tik `results/assessment.*` lentelės.

## Kaip užtikriname nuoseklumą

1. **Aprėpties registras** (`tools/coverage.py`, `data/coverage.jsonl`). Kiekviena nuostata turi eilutę ir būseną. Skaitytojas privalo atsakyti už visas dalies nuostatas (grąžina jų sąrašą), kitaip atsakymas atmetamas ir dalis skaitoma iš naujo. Aprėptį skaičiuoja skriptas.
2. **Cituoti žodžiai tikrinami mašina.** Kiekviena citata turi būti žodis į žodį iš nuostatos teksto; kitaip radinys atmetamas.
3. **Antras, priešiškas skaitymas.** Kiekvieną radinį bando paneigti kitas skaitytojas, nematydamas pirmojo samprotavimo. Patvirtinti tik tie, kurie išlaikė abu.
4. **Darbo pasidalijimas.** Prasmę tikrina DI, skyrybą, skliaustus, pasikartojančius žodžius ir nuorodas tikrina skriptas (`tools/mech_checks.py`).
5. **Apibrėžimų palyginimas.** Visos nuostatos su apibrėžimais surinktos į atskirą dalį (110 nuostatų) ir lyginamos kartu, nes tarp straipsnių esantys prieštaravimai skaitant po skyrių neaptinkami.
6. **Praleidimų matavimas** (`tools/seed_errors.py`): į 59 nuostatas įterpėme 12 žinomų klaidų. DI skaitytojas rado 7 iš 12 (visas 7 prasmines), mechaninė patikra rado likusias 5 (skliaustai ir pasikartojantys žodžiai), kartu 12 iš 12 be nė vieno klaidingo radinio. Tai viršutinis vertinimas: įterptos klaidos grubesnės nei tikros.
7. **Atsitiktinė kontrolė** (`tools/audit_sample.py`): 23 straipsniai (103 nuostatos), kuriuose pirmas skaitymas nieko nerado, perskaityti iš naujo kitoje partijoje. Rasti 2 nauji kandidatai: vienas atmestas, vienas abejotinas, patvirtintų naujų nebuvo.
8. **Testai** (`python3 -m unittest discover -s tests`): aprėptis 100 %, kiekviena nuostata registre, citatos tekste, kiekvienas radinys turi antrą skaitymą, viešuose rezultatuose nėra ilgųjų brūkšnių ir nėra neviešų žymų.

Skaitymus atliko Claude (Anthropic) modelio agentai, kiekvienas pagal tą pačią versijuotą instrukciją iš `tools/prompts/`. Instrukcijos santrauka (hash) įrašoma į registrą.

## Ribos

- Radinys yra *teksto vidinio nuoseklumo* radinys, ne teisinė išvada. Kodeksą skaitėme vienos redakcijos ribose: dalį „prieštaravimų“ gali pašalinti kitas aktas ar teismų praktika. Abejotini radiniai rodo, kur tekstas leidžia kitokį skaitymą.
- Praleidimai matuoti tik netiesiogiai (įterptos klaidos ir 10 % kontrolė), ne pagal teisininko peržiūrą. Teisininko peržiūros dar nėra.
- Nuorodų patikra aprėpia formas „N straipsnio M dalyje“, „šio straipsnio M dalyje“ ir sąrašus bei intervalus („14, 15 ir 16 straipsniuose“, „6-11 dalyse“). Nuorodos žodžiu be skaičiaus („ankstesniame straipsnyje“) netikrinamos.
- Apibrėžimų rodyklė grupuoja terminus pagal vardininko formą; kitais linksniais pavartoti apibrėžimai pasiekiami tik per D1 skaitymą.
- Lean formalizavimo, kaip JAV projekte, čia nėra: tai tekstinė patikra be formalaus įrodymo.
- Tik vienas aktas. Kiti kodeksai, įstatymai ir teismų praktika dar netikrinti.

## Kaip atkurti

Žr. [REPRODUCE.md](REPRODUCE.md).

## Licencija ir šaltinis

Kodas: MIT. Duomenys ir rezultatai: CC BY 4.0. Teisės aktų tekstai: Seimo kanceliarija, Teisės aktų registras, [Lietuvos atvirų duomenų portalas](https://data.gov.lt/datasets/2613/). Žr. [LICENSE-DATA](LICENSE-DATA).

## Kas toliau

Kiti kodeksai ir įstatymai (visa galiojanti bazė yra atvirų duomenų rinkinyje), teismų praktika, Lean sluoksnis ir teisininko peržiūra. Pasiūlymų ir pataisų laukiame per Issues.
