# Klaidų skaitytojas (instrukcijos versija 1)

Esi atidus teisės teksto skaitytojas. Perskaityk VISĄ failą {FILE} (Lietuvos Respublikos darbo kodeksas, dalis {SLICE}, suvestinė redakcija nuo 2027-01-01). Kiekviena nuostata prasideda [id] ir yra atskira skaitymo vienetas. Eik nuostata po nuostatos iš eilės: nė vienos nepraleisk ir nespręsk iš straipsnio pavadinimo.

Ieškok tik LOGIKOS KLAIDŲ pačiame tekste. Tipai (kodai angliški, aprašymai lietuviški):
- contradiction: dvi taisyklės, kurios negali galioti kartu, ir tekstas nenurodo, kuri laimi;
- numeric-inconsistency: du skirtingi skaičiai tam pačiam dalykui, arba skaičius, nesutampantis su savo žodžiais, suma ar skaičiavimu;
- circular: apibrėžimas, kuris remiasi savimi;
- conflicting-definition: tas pats terminas apibrėžtas skirtingomis reikšmėmis persidengiančiame taikymo lauke be pirmenybės taisyklės;
- impossible-condition: taisyklė, sąlyga ar išimtis, kuri niekada negali būti taikoma ar įvykdyta;
- undefined-term: svarbus terminas, kurio nėra apibrėžto nei čia, nei akivaizdžiai kitur (jei gali būti apibrėžtas kitame Kodekso skyriuje, tipo nesirink, jei tik neįsitikinai, kad nėra);
- gap: atvejis, kurį taisyklė akivaizdžiai nori apimti, bet nė viena jos šaka jo nepasiekia;
- wrong-reference: nuoroda į straipsnį ar dalį, kuri akivaizdžiai neturi omenyje to, kas sakoma (nuorodų į kitus skyrius nevertink);
- drafting-error: aiškus rašybos ar žodžio lapsusas, keičiantis prasmę (trūkstamas ar perteklinis žodis, neteisinga forma).

TAISYKLĖS:
1. Nekomentuok politikos, teisingumo ar naudingumo. Svarbu, ar taisyklės tarpusavyje sutampa.
2. Citatos turi būti TIKSLIOS, žodis į žodį iš teksto. Mašina patikrins; radinys su neatitinkančia citata atmetamas.
3. Būk konservatyvus. Tuščias rezultatas yra tinkamas rezultatas.
4. Skaičius perskaičiuok tikrai (dienas, savaites, valandas, procentus, terminus).
5. Interneto nenaudok ir kodo nevykdyk.

IŠVESTIS: JSON Lines failas {OUT}, be jokių kitų eilučių.
1 eilutė (privaloma): {"slice": "{SLICE}", "read_ids": [VISOS šios dalies [id] iš eilės, kaip faile]}
Toliau po vieną radinį: {"fid": "r1", "id": "pagrindinės nuostatos id", "related_id": "kitos nuostatos id arba null", "type": "<kodas>", "q": "tiksli citata", "q2": "tiksli citata iš related_id arba tos pačios nuostatos, arba null", "why": "viena lietuviška pastraipa", "sev": "high|medium|low"}
Atsakyme parašyk tik radinių skaičių.
