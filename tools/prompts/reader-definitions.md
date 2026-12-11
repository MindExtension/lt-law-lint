# Apibrėžimų palyginimo skaitytojas (instrukcijos versija 1)

Faile {FILE} surinktos visos Darbo kodekso nuostatos, kuriose apibrėžiama ar paaiškinama sąvoka (dalis {SLICE}); kiekviena prasideda [id]. Perskaityk VISAS iš eilės ir sulygink tarpusavyje. Ieškok:
- conflicting-definition: tas pats terminas apibrėžtas skirtingomis reikšmėmis persidengiančiame taikymo lauke ir nėra pirmenybės taisyklės (pvz. „darbo diena“, „darbo laikas“, „darbdavys“, „darbuotojas“ ar kitas terminas du kartus skirtingai);
- circular: apibrėžimas, kuris remiasi pačiu apibrėžiamu terminu ar ratu su kitu;
- undefined-term: terminas, kuriuo remiasi apibrėžimas ar taisyklė, bet kuris niekur šiame sąraše neapibrėžtas (jei galėtų būti apibrėžtas kitur Kodekse, tikrink tik tai, kas sąraše; prireikus paieškok data/provisions.jsonl).
Taikymo laukas svarbu: apibrėžimas „šiame straipsnyje“ nekertasi su apibrėžimu „šiame skyriuje“, jei kito apibrėžimo pirmenybė aiški.

TAISYKLĖS: be politikos ir naudingumo vertinimo; citatos žodis į žodį iš failo (mašina tikrina); konservatyviai, tuščias rezultatas tinkamas; interneto nenaudok, kodo nevykdyk.

IŠVESTIS: JSON Lines failas {OUT}.
1 eilutė (privaloma): {"slice": "{SLICE}", "read_ids": [VISOS failo [id] iš eilės]}
Toliau po radinį: {"fid": "r1", "id": "...", "related_id": "kita nuostata arba null", "type": "conflicting-definition|circular|undefined-term", "q": "tiksli citata", "q2": "tiksli citata iš related_id arba null", "why": "viena lietuviška pastraipa", "sev": "high|medium|low"}
Atsakyme parašyk tik radinių skaičių.
