# Misja 3: „Ostatnia kolejka w Dokach” — projekt (niezaimplementowany)

## Fabuła i cel
Sobota, 21:50. Po derbach Ekipa z Doków zabrała waszą 30-letnią flagę i powiesiła ją nad barem w **The Anchor** (środek Doków). Ostatni pociąg: **23:40**.
1. Przedostać się do Doków (najlepiej zaułkami, zanim czujki podniosą alarm).
2. Odbić flagę: rozbić obstawę, Lider „zdejmuje” flagę przez 6 s. Demolka pubu opcjonalnie (+sława).
3. Uciec na dworzec przez Plac Stadionowy, gdzie po kradzieży flagi stoi kordon prewencji.

**Wygrana:** Lider z flagą + min. 4 osoby z ekipy na peronie przed 23:40.
**Porażka:** Lider aresztowany; Lider znokautowany > 20 s; zostaje sam Lider; pociąg odjechał.

## Strefy
| Strefa | Zawartość | Rola |
|---|---|---|
| A. Zajezdnia (start) | wraki autobusów, 3 neutralnych kibiców | bezpieczna; pewna rekrutacja; tu uciekają jednostki z niskim morale |
| B. Market Street | 3 puby, monopolowy, kebab, bukmacher; 2 patrole po 2; 3 CCTV; tajniak | alkohol i rekruci, dużo świadków |
| C. Zaułki i kanał | podwórka, most kolejowy, diler pod mostem; ciemno, bez kamer | skradanie, ryzyko zasadzki |
| D. Doki | 3 czujki, 4 grupy po 3–4, The Anchor z Szefem + 5 | cel; czujka dobiegnie do pubu = alarm w całych Dokach |
| E. Plac Stadionowy + dworzec | posterunek (Kingsway), 3 suki, barierki, peron | finał: kordon do przebicia / obejścia przez parking / odciągnięcia boomboxem |

Trasy: głośna A→B→D, cicha A→C→D, mieszana (B po piwo, dalej zaułkami).

## Jednostki
**Ekipa (start 7, limit 14):** Lider (aura r=150 blokuje ucieczkę, rekrutuje, niesie flagę), Prowodyr (okrzyk +30 agresji, raca), Zawodnik ×2 (HP, przewraca, alkohol ×2 premii i ×2 szybciej schodzi), Szczur (cichy, widzi +50%, przechwytuje czujki, wyłącza CCTV w 4 s), Kibol ×2, Rekrut (morale maks. 70, odchodzi, gdy Lider padnie).
**Doki:** Czujka (nie walczy, biegnie alarmować), Bojówkarz (grupy 3–4, pościg do 8 kratek), Szef (150 HP, +20 morale swoim; po nokaucie rywale −40 morale).
**Policja:** policjant z pałką (patrol w parze, areszt leżących), tajniak (aresztuje samotnych: nikt z ekipy w r=120), suka (4 policjantów, blokuje ulicę), prewencja (6 tarcz, z przodu 25% obrażeń, spycha, szyk pęka po 3 nokautach).
**Cywile:** przechodzień (999, 4 s), barman (zamyka pub przy wysokim poziomie poszukiwań), sklepikarz (roleta przy bójce), neutralny kibic (rekrutowalny; widzi waszą wygraną = łatwiej, przegraną = ucieka).

## Liczby
- Agresja −1/4 s (sprint ×2); A<30: ciosy −30%, morale −1/2 s; morale<25 bez aury Lidera = ucieczka do A.
- Pub: £5, 8 s: A+40, M+15, +1 promil (3 promile = zatacza się). Tabletki £10: A+60, M+30, po 90 s zjazd M−40.
- Rekrutacja: 5 s; 40% + 5%/osoba ekipy obok + 3%/pkt sławy + 20% za kolejkę w tym pubie + 15% gdy widział wygraną; porażka = blokada 30 s.
- Poziom poszukiwań rośnie tylko po zgłoszeniu. Pula policji skończona: 8 pieszych, 3 suki, 2 oddziały prewencji. Spadek po 30 s bez zgłoszeń.
- HEAT: smash 2, beatCiv 3, beatRival 1, beatCop 4, fire 4, flag 6. Zegar: 1 s gry = 10 s zegara.

## Szkielet logiki (do wdrożenia)
- `TRIGGERS` {id, once, when(), then(dt)} sprawdzane co klatkę: intro (patrole + tajniak), lookouts (watch→run→dockAlert, wszystkie grupy 'hunt'), bossDown, takeFlag (kanał 6 s, tylko gdy 0 strażników w r=120; przerwanie cofa ×2; po sukcesie heat +6, cordon na placu, Doki gonią), flagDrop/flagPick, win, loseArrest/loseKO/loseCrew/loseTrain, warnTrain (−15 min).
- `dispatcher`: report() podnosi heat; tick() co cd: poziom ≥4 → prewencja (cd 50), ≥2 → suka z 4 (cd 35), ≥1 → 2 pieszych (cd 25); pusta pula → komunikat „nie mają już kogo wysłać”.
- `riotTick`: marsz w szyku 45 px/s, frontArmor 0.25 w szyku, shieldPush, areszt leżących za linią, breakFormation po 3 nokautach. `deployCordon(area, 2)` – tryb cordon, reaguje na 150.
- `moraleTick`, `drinkRound`, `recruitTick`, `CIVIL.onFight/onAssault` wg liczb wyżej.

Już jest w grze: puby, diler, poziom poszukiwań, świadkowie, posterunek i radiowozy, rywale z szefem.
Do dopisania: czujki, flaga, skończona pula, prewencja z tarczami, tajniak, rekrutacja z szansą, ucieczka przy niskim morale, nowa mapa ze strefami.
