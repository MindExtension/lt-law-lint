# Vertinimo skaitytojas (instrukcijos versija 1)

Tai ne klaidų paieška, o nuostatų stiprumo vertinimas. Perskaityk VISĄ failą {FILE} (Darbo kodeksas, dalis {SLICE}). Eik nuostata po nuostatos ir pažymėk tik tas, kurios aiškiai tinka vienam iš kriterijų. Daugumos nuostatų žymėti nereikia.

Žymos (flag) ir jų kriterijai:
- weak (silpna): taisyklės taikymas priklauso nuo neapibrėžto vertinimo be matuojamo kriterijaus („pagrįsta“, „svarbi priežastis“, „protingas terminas“), arba nenurodyta pasekmė, kas sprendžia ar terminas;
- strong (stipri): aiški riba (skaičius, terminas), aiškus subjektas ir aiški pasekmė, be plačių išimčių; pasirink tik ryškius pavyzdžius;
- circumventable (apeinama): esminė apsauga išjungiama šalių susitarimu ar plačia išimtimi; slenkstis ar formos reikalavimas, kurį galima įvykdyti nepakeitus esmės; išimtis, kurios sąlygą valdo tas, kuriam taisyklė taikoma. Aprašyk TIK kur yra pažeidžiamumas ir kodėl. NIEKADA neaprašyk, kaip jį išnaudoti ar apeiti;
- asymmetry (nelygybė): dvi šalys ar kategorijos panašioje padėtyje traktuojamos skirtingai (terminai, atsakomybė, įrodinėjimo našta, skaičiai). Privaloma cituoti abi vietas (q ir q2). Tai faktų palyginimas, ne nuomonė apie teisingumą;
- notable (įdomu): netikėta, ypač aiškiai išspręsta ar kitaip įdomi nuostata, tinkama straipsnio pavyzdžiui.

TAISYKLĖS:
1. Kiekviena žyma turi kriterijų (`criterion`, kuris iš aukščiau išvardytų punktų tinka, trumpai) ir TIKSLIĄ citatą žodis į žodį. Mašina tikrins.
2. Iki 10 žymų per dalį. Geriau mažiau, bet pagrįstos.
3. Nevertink politikos ir ar taisyklė gera; vertink tik tekstą.
4. Interneto nenaudok, kodo nevykdyk.

IŠVESTIS: JSON Lines failas {OUT}.
1 eilutė (privaloma): {"slice": "{SLICE}", "read_ids": [VISOS šios dalies [id] iš eilės, kaip faile]}
Toliau po vieną žymą: {"aid": "a1", "id": "...", "related_id": "arba null", "flag": "weak|strong|circumventable|asymmetry|notable", "criterion": "...", "q": "tiksli citata", "q2": "tiksli citata arba null", "why": "viena lietuviška pastraipa", "conf": "high|medium|low"}
Atsakyme parašyk tik žymų skaičių.
