# Olsztyn lat 90.: projekt miejsc, jedno po drugim

Zasada: układ bierzemy z planu (Overture/OpenStreetMap), stan z lat 90. ze źródeł. Oznaczenia: **[P]** potwierdzone w źródle, **[Z]** założenie do sprawdzenia.

Dane miejsca z planu: `pobierz.py katalog`, potem `okolica.py katalog x0 y0 x1 y1`. W grze miejsce opisują pola `place`, `schody`, `skarpy`, `rek`, `lampy`, `miejsca` i `ob` w `MIASTA.olsztyn`.

| nr | miejsce | stan |
|---|---|---|
| 1 | Hala Urania | zrobione, zatwierdzone |
| 2 | Stadion i otoczenie | zrobione, zatwierdzone |
| 3 | Targ Rybny i Wysoka Brama | zrobione, zatwierdzone |
| 4 | Stary ratusz i rynek | zrobione, zatwierdzone |
| 5 | Zamek, amfiteatr i park Podzamcze | zrobione, zatwierdzone |
| 6 | Dworzec Główny i PKS | zrobione, zatwierdzone |
| 7 | Plac Dunikowskiego („szubienice”) i planetarium | zrobione, zatwierdzone |
| 8 | Osiedla bloków: podwórka, place zabaw, parkingi | zrobione, zatwierdzone |
| 9 | Podwórka kamienic i garaże | zrobione, zatwierdzone |
| 10 | Kamienice wprost do ulic, betonowe garaże | zrobione, zatwierdzone |

## 1. Hala Urania
- [P] Otwarta 1.09.1978, projekt W. Piątkowski i H. Gotz; elewacje z płyt metalowych, skojarzenia z podbojem kosmosu (sztuka-architektury.pl, visit.olsztyn.eu).
- [P] Pierścień żelbetowy o średnicy 70 m, stalowa kopuła do 27 m (wyniki wyszukiwania: onet.pl). W hali także mała sala i siłownia (Wikipedia).
- [P] Rzeźba „Gimnastycy” (też „Rytm”), Ryszard Wachowski, 1978, ok. 30 m na północny zachód od hali (zabytki.olsztyn.eu). Miejsce z planu: kratka 463,436. [Z] wygląd postaci.
- [P] Schody łączące halę z al. Piłsudskiego (podpis zdjęcia, fotopolska.eu); trzy ciągi z planu. [Z] w grze biegi stoją równo z siatką (`schodyGeo`): dwa od alei na taras, jeden od alejki na placyk z rzeźbą; wschodni ciąg przesunięty względem planu o ok. 10 kratek na zachód.
- [P] Parking na ok. 200 aut obok hali, wjazd od al. Piłsudskiego (konferencje.pl, czas późniejszy). [Z] podział: pas przy alei i plac od wschodu.
- [Z] Maszty (tylko flagi polskie), donice, słupy ogłoszeniowe, położenie niskiego pawilonu od południa, nawierzchnie.
- Nie ma: lodowiska, garażu podziemnego i nowej elewacji (2021-2023) [P]; dzisiejszej drogi na zachód od hali (ul. Mazowieckiego/Obiegowa) [Z].

## 2. Stadion
Źródła: stomilolsztyn.com/stadion (cztery zdjęcia z 1978, plan trybun, zdjęcia z 2015), pl.wikipedia.org, obrysy z planu miasta. W grze: `STD`, `gruntStadion`, `gruntBoiska` w index.html, `ob_stadion` i `ob_kasa` w `budynki/gra.py`.
- [P] 1978, czyn społeczny na Dożynki; 16 800 miejsc, w tym 3500 pod dachem; boisko 105 x 68 m, asfaltowa bieżnia do 2018.
- [P] Maszty oświetleniowe dopiero z 2015: usunięte z gry.
- [P] Położenie i obrys: boisko dłuższym bokiem w poprzek al. Piłsudskiego, trybuna kryta od zachodu (cztery części, kratki y 324-369), odkryta podkowa od południa przez wschód po północny łuk, przerwa na północnym zachodzie.
- [P] Ze zdjęć: ławki z desek na przemian żółte i szare, jasne schody między sektorami, zielone ogrodzenie, loża z piaskowca, daszek z blachy falistej z żółtym okapem, brązowe balustrady i ciemne słupy schodów, auta wzdłuż drogi za trybuną i duży asfaltowy parking.
- [P] Kasy po obu stronach wejścia głównego od południowego zachodu (plan klubu); zegar na łuku, sektor biało-niebieski na trybunie odkrytej, Muzeum Sportu w świetlicy klubowej 1988-2004 (Wikipedia).
- [Z] Kształt dachów nad całą trybuną (na zdjęciach widać tylko fragment daszka), wysokości, który łuk z zegarem (przyjęty północny), miejsce świetlicy (południowy szczyt), położenie sektora biało-niebieskiego, wygląd kas, boczne boiska, place, lampy i zieleń, stan ławek w latach 90.
- [P] Marka opon Kormoran od 1994 (pl.wikipedia.org, Michelin Polska). Logo Kormorana i herb MOKS Stomil Olsztyn 1945 przerysowane z obrazków od autora gry (`budynki/herb.py`, `KORMORAN` w index.html).
- [Na życzenie autora] Litery STOMIL OLSZTYN, herb i tablica Kormorana na dachu trybuny, bandy przy boisku, dwa wyjścia spod ziemi dla piłkarzy na linii środkowej. Bez potwierdzenia w zdjęciach.
- [Z] Banery na ogrodzeniu, tablica na koronie obok zegara, billboard przy ul. Leonharda, przebieg ogrodzenia dookoła podkowy, schody na koronę od zewnątrz, ścieżki wydeptane, kępy i gatunki drzew.
- [P] Dojście do kas: w planie miasta (Overture/OSM) od al. Piłsudskiego do wejścia głównego biegnie prosta droga tylko dla pieszych, ok. 117 m, a auta wjeżdżają na parking od zachodu. Model terenu (elevation-tiles-prod) daje ok. 4,5 m spadku od alei do kas.
- [Z pamięci autora] Dojście szerokie, jeden stopień co 2-3 m, przystanek autobusowy u góry, przy ulicy. Zdjęć nie znaleziono.
- [Na życzenie autora] Plac przed kasami symetryczny po obu stronach dojścia (ławki, latarnie, donice); stopnie zaczynają się na krawędzi placu.
- [Na życzenie autora] Przystanek z wiatą przy schodach, od strony ulicy; wygląd wiaty (rury, szyby, daszek z blachy falistej, ławka) [Z].
- [Z] Szerokość 13 m, stopień co 3 m, nawierzchnia z płyt, murki i lampy po bokach, przejście dla pieszych przy przystanku; czy zachodni wjazd na parking istniał już w latach 90.
- Nie ma: krzesełek plastikowych, masztów, osiedla na południe od stadionu (budowa „Park 69”), pływalni na zachód od parkingu.

## 3. Targ Rybny i Wysoka Brama
- [P] Od lat 60. betonowy plac z latarniami i ławkami, pl. gen. Świerczewskiego do ok. 1990; pierzeja zachodnia z lat 2001-2003. Daty pierzei wschodniej źródła podają różnie (pierwsza połowa lat 90. albo 2002).
- [P] Dom „Gazety Olsztyńskiej” z czerwonej cegły, odbudowany w 1989.
- [P] Brama bez mozaiki (2003) i bez odsłoniętych fundamentów (2012). Na pl. Jedności Słowiańskiej rzeźby kobiet i popiersie M. Lengowskiego.
- W grze: `ob_gazeta` i przybudówka w `ob_brama` (`budynki/gra.py`), rekwizyty `kobieta` i `popiersie`, place w planie `MIASTA.olsztyn`.
- [P] Na miejscu rozebranego pomnika („iglicy”) rzeźby kobiet i popiersie M. Lengowskiego na skwerze po zachodniej stronie placu; od wschodu do bramy przylega niższa, czterokondygnacyjna przybudówka (pl.wikipedia.org, plan miasta).
- [Z] Pierzeja wschodnia zostaje (źródła: pierwsza połowa lat 90. albo 2002); trawnik w miejscu pierzei zachodniej; wygląd Domu „Gazety” poza czerwoną cegłą (dwie kondygnacje, dwuspadowy dach, szczyt nad wejściem), wygląd i ustawienie rzeźb, ławek, lamp, donic i drzew.
- [Na życzenie autora] Staromiejska poprowadzona prosto osią przejazdu Wysokiej Bramy do 11 Listopada (w planie miasta trafiała na ukos), płytki, latarnie i donice po obu stronach [Z].
- Nie ma: zaułka przez plac (powstał z nową zabudową), torowiska tramwaju z 2015, wzorów ryb w bruku z remontu placu.

## 4. Stary ratusz i rynek
- [P] Ratusz odbudowany 1946-1949 bez wieży, pod tynkiem; wieżyczka i gotycka elewacja dopiero z 2003: **wieżyczka do usunięcia z gry**.
- [P] Kamienice z lat 50. ze sgraffito.
- [P] Ratusz ma cztery skrzydła wokół podwórka, ok. 25 x 35 m, dwie kondygnacje (plan miasta); od 1952 biblioteka.
- [P] Kamienice w podcieniach po wschodniej stronie, wśród nich Dom Burmistrza (nr 11) z ostrymi łukami; z tej strony gra pokazuje tylko tyły. Restauracja Staromiejska (nr 4/6) działa od 1958. Po zachodniej stronie Kołłątaja rząd kamieniczek z XVIII w. (pl.wikipedia.org).
- [Na życzenie autora] Układ całej starówki sprawdzony z planem miasta: `starowka.py` układa domy w zwarte pierzeje z prawdziwych obrysów (wcześniej były dziury, brakowało m.in. rzędu między Kołłątaja a Podwalem); ulica obiega rynek z czterech stron.
- [P] Kościół św. Jakuba ok. 25 x 59 m, dłuższą osią wzdłuż ul. Długosza (wcześniej obrócony o 90 stopni); kościół ewangelicki przy Zamkowej.
- [P] Południowe skrzydło ratusza: gładki dach dwuspadowy z murkami szczytowymi, okienka w szczycie, kamienny portal; przy rynku kamienice ze schodkowym szczytem i podcieniami (od zachodu) oraz z falistym szczytem (zdjęcia i opis: medievalheritage.eu).
- [Z] Kolor tynku i okna ratusza sprzed 2003; podcienia na pierzei północnej, kolory, szczyty i wzory sgraffita; nawierzchnia rynku, parasole, ławki, donice; wygląd obu kościołów i to, że wieże stoją od południa.
- Nie ma: fontanny i sceny z późniejszego remontu rynku. Zamek stoi jeszcze po staremu (miejsce 5).

## 5. Zamek
- [P] Sucha fosa (od 1845), grobla zamiast mostu, w części fosy amfiteatr, na dziedzińcu studnia i „baba pruska”; w parku Podzamcze rzeźba „Łyna” Wachowskiego (1957).
- [P] Rzut 54 × 58 m: skrzydło północne z krużgankiem i gładkim szczytem, skrzydło południowe z czarną drewnianą hurdycją, schodkowym szczytem i oknem kaplicy w białej ramie, baszta na kwadratowej podstawie z dwoma jasnymi pasami i stożkowym hełmem (1926), otynkowane skrzydło z 1758 z bramą od miasta; zewnętrzny mur z okrągłą basteją (plan miasta, pl.wikipedia.org, rzuty i zdjęcia: medievalheritage.eu).
- [P] Długi ceglany budynek z murem pruskim w szczycie i jasny domek na ceglanym podmurowaniu po południowej stronie ul. Zamkowej.
- [Na życzenie autora] Zamek styka się z Łyną (mur i basteja nad samą wodą, alejka nad rzeką tu przerwana) i z amfiteatrem (wspólny mur). Scena amfiteatru ma dach.
- [Z] Kolor tynku skrzydła od miasta, liczba okien; w amfiteatrze liczba rzędów, drewniane ławki, scena z desek, wygląd jej dachu (blacha na stalowych słupach); mur od północy w całości (dziś są fragmenty); drzewa, latarnie i ławki.
- Bez: aleje Gelsenkirchen i Châteauroux w dzisiejszej postaci, ławeczka Kopernika (późniejsze).

## 6. Dworzec i PKS
- [P] Otwarty w 1971 (Z. Kłopocki): hala PKP (ok. 1000 m2) i mniejsza PKS połączone poczekalnią, antresola z barem WARS, aluminiowa stolarka, biurowiec z 1973. Po 1989 kolorowe reklamy i stoiska.

[P] Plan parteru z 1971 r. i obrysy: PKP i PKS to jeden budynek w kształcie litery L (wspólna poczekalnia w narożniku). Skrzydło kolejowe 96,5 m równolegle do torów, autobusowe 59,5 m prostopadle do niego, biurowiec 36,5 m na łączniku na wysokości piętra (dworzec.fro.olsztyn.pl). Na dachu napisy DWORZEC KOLEJOWY i DWORZEC AUTOBUSOWY, dwa wejścia ze skośnymi daszkami, wiaty na peronach 2-4. Po 1989 budki handlowe, reklamy i blacha na szybach parteru.
[P] Ulice: dzisiejszy przebieg jezdni pl. Konstytucji 3 Maja 1:1 (życzenie autora), bez torów tramwajowych z 2015 r. i bez McDonald's.
[P] Podjazd pod halą PKP i trawnik ze ścieżkami: zdjęcie z góry z lat 70. (bazakolejowa.pl).
[P, pamięć autora] Dworcowa dochodziła prosto do dworca (dziś tego odcinka nie ma), a pod wieżowcem przy dworcu autobusowym był zajazd dla taksówek.
[Z] Przebieg tych dwóch odcinków, wjazd na plac PKS z pl. Konstytucji, Polonezy jako taksówki.
[Z] Liczba i układ stanowisk PKS (11), treść szyldów, budki i szczęki, postój taksówek, zestawienie pociągów. Napis DWORZEC AUTOBUSOWY był od strony placu; w grze stoi na szczycie skrzydła, bo ściana zachodnia jest niewidoczna.

## 7. Plac Dunikowskiego i planetarium
- [P] Pomnik X. Dunikowskiego odsłonięty w 1954 r.: dwa granitowe pylony po ok. 13 m na sześciennych cokołach, między nimi schody; płaskorzeźby wojny i pokoju na pylonie wschodnim, żołnierz pod nawisem na zachodnim. Od 1993 r. w rejestrze zabytków, plac służył jako parking.
- [P] Układ parkingu (trzy alejki postojowe), wyjazd i trzy biegi schodów na E. Plater oraz murek od alei: z OpenStreetMap/Overture. Świerki i jałowce przy cokołach: ze zdjęć.
- [Z] W grze rzeźby są na ścianie południowej, bo kamera widzi tylko południe i wschód; naprawdę patrzą na północ, w stronę parkingu i ul. Kopernika. Trzy maszty, ławki i słup ogłoszeniowy: uzupełnione.
- [P] Planetarium Lotów Kosmicznych (19.02.1973, L. Gosławski i J. Miścicki), al. Piłsudskiego 38, kopuła 15 m: cofnięty kamienny parter, wysunięte piętro z żaluzjami, taras, szerokie schody, skarpa z głazami i mur z kamienia wg zdjęć z lat 70. (Archiwum Państwowe w Olsztynie, zespół 2887). Obok BWA. W atrium 205 emaliowanych blach Stefana Knappa i kamienne kule.
- [P] Położenie i kierunek jak na mapie i zdjęciach: po południowej stronie alei, wejście, schody i plac od zachodu, aleja po lewej ręce wchodzącego. Front, napis i mozaika są więc odwrócone od kamery; widać dach z kopułą, atrium i skrzydła od południa i wschodu. Szerokie schody schodzą z wejścia na plac wprost na trzy maszty (ustawienie masztów na osi: na życzenie).
- [Z] Skrzydła uproszczone, okna od wschodu i rozmieszczenie ławek uzupełnione. Centaurus i Aura pominięte (późniejsze).
- Źródła: pl.wikipedia.org (Pomnik Wyzwolenia Ziemi Warmińsko-Mazurskiej, Planetarium w Olsztynie), dzieje.pl, oko.press, spidersweb.pl, olsztyn.ap.gov.pl.

## 8. Osiedla bloków

- Dane: `osiedla.py` (uruchamiać po `generuj.py`) zapisuje w `OSIEDLA` prawdziwe podjazdy, chodniki, parkingi, place zabaw i boiska w promieniu ok. 40 m od bloków. Resztę układa `podworka()` w index.html, z tym samym wynikiem przy każdym uruchomieniu.
- Wieżowce stoją tam, gdzie mapa podaje co najmniej 8 pięter (97 działek, najwięcej na Kormoranie); sprite'y `blok_w`, `blok_wv`.
- Małe niskie budynki między blokami i sklepy na osiedlach to pawilony (`paw_*`, `pawm_*`), nie kamienice.
- Przed blokiem: opaska z płyt, dojście z każdej klatki, ławka, trzepak, suszarka z praniem, gazon. Przy podjazdach zatoki z trylinki i śmietniki za murkiem. Place zabaw: piaskownica, huśtawka, drabinki albo rakieta.
- Zmyślone (brak danych z epoki): dokładne miejsca zatok, trzepaków, śmietników i części placów zabaw. Mapa jest dzisiejsza, więc mogą się trafić bloki i podjazdy młodsze niż lata 90.
- Źródło o Kormoranie: https://pl.wikipedia.org/wiki/Osiedle_Kormoran

## Numery domów

- `adresy.py` (uruchamiać na końcu, po `generuj.py`, `starowka.py`, `osiedla.py`) przypisuje działkom prawdziwe adresy z państwowego rejestru (Overture Maps, theme=addresses; pobiera je `pobierz.py`).
- Na blokach numer jest malowany na szczycie, na innych domach wisi niebieska tabliczka. Kilka działek jednego długiego budynku może mieć ten sam numer.
- Rejestr jest dzisiejszy: numery z lat 90. mogły się miejscami różnić. Budynki bez adresu w rejestrze nie mają numeru.

## Układ bloków

- Bloki, wieżowce i pawilony stoją pod prawdziwym kątem z mapy (`OSIEDLA.bloki`, 14 kątów w `OSIEDLA.katy`). Jeden budynek to jedna prosta linia modułów; osobne budynki się nie stykają. Schodkowe są tylko te, które mają taki obrys w rzeczywistości.
- Wieżowce składają się z modułów po jednej klatce (16,3 m): 33 m to 2 klatki, 49 m to 3, 65 m to 4, czyli dwa dwuklatkowe złączone (np. Dworcowa 58). Punktowce ok. 34 x 17 m (Dworcowa 10-18, Kołobrzeska 13) mają osobny, głębszy model.
- Modele na każdy kąt robi `gra.py` (`bl`, `wz`, `pk`, `pw`, `pm`, `mu` + numer kąta). Po zmianie kątów trzeba je wyrenderować od nowa i wkleić `osadz.py`.


## Dworcowa 58 i okolica (pamięć autora)

- Czarny żwirowy parking za blokiem, główny wjazd od Dworcowej (`zwir` w `MIASTA.olsztyn`); przed nim dwa małe brązowe sklepiki (`ob_sklepik0/1`, napisy [Z]).
- Wydeptana ścieżka od bloku do skrzyżowania Dworcowej z Żołnierską.
- Nie było: Dworcowej 48A oraz Żołnierskiej 41A i 41B (`niema`), tylko trawnik.

Mapa postępu: `node narzedzia/mapa/zrob.js katalog`, potem wysłać katalog jako artefakt; stany miejsc są w tablicy `M` w `narzedzia/mapa/index.html`.

## Kamienice wprost do ulic

- [P] `kamienice.py` (po `osiedla.py`, przed `adresy.py` i `podworka.py`) bierze prawdziwe obrysy spoza starówki, łączy stykające się domy i układa je w proste pierzeje pod kątem z mapy. Zapisuje `KAMIENICE` w `index.html`: 16 kątów, domy oraz `zast`, czyli numery zastąpionych działek.
- Domy mają 9,6, 12,8 albo 16 m frontu i 11,2 m głębokości, wolnostojące są osobnym modelem. Modele na każdy kąt robi `gra.py`: `kd`, `ke`, `kf`, `kw`, sklep `ks`, pub `kp` + numer kąta. Po zmianie kątów trzeba je wyrenderować od nowa i wkleić `osadz.py`.
- Chodnik dochodzi do ściany, gdy dom stoi do 10 m od ulicy.
- [Z] Podział pierzei na domy, wygląd fasad i liczba pięter. Ozdobna ściana jest zawsze od strony kamery, także gdy ulica biegnie z tyłu.
- Starówka zostaje na siatce (`starowka.py`).

## Podwórka kamienic i garaże

- Garaże są betonowe, z metalową klapą albo szerokimi i wysokimi podwójnymi drzwiami (pamięć autora). Budynki bez podanego rodzaju, ok. 3 x 6 m, tuż przy dojeździe, to garaże, nie komórki. Stykające się garaże tworzą jeden prosty rząd.

- [P] Miejsca, wymiary i kąty 851 małych budynków (garaże, komórki, trafostacje, altany) oraz ok. 640 dojazdów pochodzą z dzisiejszego planu miasta (Overture Maps): `narzedzia/olsztyn/podworka.py`, uruchamiać po `osiedla.py`. Trzy długie rzędy garaży na północ od stadionu stoją jak na planie.
- [Z] Rodzaj budynku, gdy plan go nie podaje (komórka, garaż, trafostacja), kolory bram, nawierzchnia dojazdów (kocie łby w centrum, tłuczeń poza nim). Które garaże są młodsze niż lata 90., nie wiadomo.
- [Z] Urządzenie podwórek (`podworkaKamienic` w index.html): trzepaki, śmietniki, suszarki, ławki, ogródki z warzywami, dodatkowe komórki. Zdjęć ani opisów olsztyńskich podwórek z lat 90. nie znaleziono.
- Bryły rysuje `szopa()` w przeglądarce pod dowolnym kątem, więc nie ma dla nich gotowych obrazków.

## Postacie

Ludzie są rysowani z tej samej skali co miasto: 1,78 m to ok. 25 px przy powiększeniu 1 (drzwi ok. 24 px, auto 3 m). `OUTFITS` w `index.html` opisuje wzrost (m), ubranie i głowę, a `renderHuman` składa z tego bryłę 3D z buforem głębi i światłem budynków. Pozy: 8 klatek chodu, stanie, zamach, cios, leżenie, siedzenie, kucanie, ręce w górze, jazda motocyklem.

Przechodnie: 16 typów po dwa zestawy ubrań (`PEDS` – częstość `ile`, `PRZEBRANIA` – drugi zestaw), policja: 6 patrolowych i 3 z prewencji (`COPY`, `rodzCop`). Klatki powstają przy pierwszym użyciu (`klatkaCzl`) w dwóch wielkościach. Nowy typ potrzebuje wpisu w `OUTFITS`, `PRZEBRANIA`, `PEDS` i portretu z `narzedzia/portrety/portrety.py` w `PORT`.
