#!/usr/bin/env python3
"""
generuj_budynki.py – seria grafik budynków z polskiego miasta lat 90.
do izometrycznej gry taktycznej (styl prerenderowanego 3D z RTS-ów ok. 2000 r.).

Co robi:
  1. Dla każdego budynku z bazy BUDYNKI składa prompt: wspólny styl (rzut izometryczny,
     płaskie pochmurne światło, jednolite białe tło) + opis budynku + mikrodetale lat 90.
     + lista rzeczy zakazanych (klimatyzatory, kamery, smartfony, nowe auta...).
  2. Wysyła prompt do OpenAI Images API (domyślnie dall-e-3, quality="hd")
     i zapisuje wynik jako PNG w folderze budynki_lata_90/.
  3. Opcjonalnie wycina białe tło -> budynki_lata_90/sprite/*.png (przezroczyste sprite'y).
     Metoda "pillow" (domyślna): zalewanie od krawędzi obrazu, więc białe elementy
     W ŚRODKU budynku (firanki, pranie, ramy okien) zostają nietknięte.
     Metoda "rembg": sieć neuronowa (pip install rembg), lepsza przy cieniach.
  4. Zapisuje manifest.json z promptem wysłanym i promptem przepisanym przez model.

Instalacja:
  pip install openai pillow            (+ opcjonalnie: pip install rembg)
  export OPENAI_API_KEY="sk-..."       (Windows PowerShell: $env:OPENAI_API_KEY="sk-...")

Przykłady:
  python generuj_budynki.py                       # wszystkie budynki, po 1 wariancie
  python generuj_budynki.py --lista               # pokaż dostępne budynki
  python generuj_budynki.py --tylko blok_wielka_plyta bar_piwny --warianty 3
  python generuj_budynki.py --tylko-tlo           # tylko wytnij tło z już pobranych plików
  python generuj_budynki.py --sucho               # wypisz prompty, nic nie wysyłaj
  python generuj_budynki.py --model gpt-image-1   # nowszy model (patrz uwaga niżej)

Uwaga: dall-e-3 zawsze przepisuje prompt po swojemu (revised_prompt w manifeście)
i nie umie przezroczystego tła. Jeśli Twoje konto ma gpt-image-1, skrypt obsłuży
go tym samym poleceniem (quality="high", background="opaque" – białe tło i tak
wycinamy sami, żeby wszystkie sprite'y były obrabiane jednakowo).
"""

import argparse
import base64
import json
import random
import sys
import time
from datetime import datetime
from pathlib import Path

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
except ImportError:
    sys.exit("Brak biblioteki Pillow: pip install pillow")

# ---------------------------------------------------------------- ustawienia
FOLDER = Path("budynki_lata_90")
FOLDER_SPRITE = FOLDER / "sprite"
MANIFEST = FOLDER / "manifest.json"

PAUZA_S = 15            # odstęp między zapytaniami (limit dall-e-3 zależy od poziomu konta)
PROBY = 5               # ile razy ponawiać zapytanie po błędzie przejściowym
BACKOFF_S = 20          # pierwsza pauza po błędzie; potem rośnie x2 (+ losowy rozrzut)

# ---------------------------------------------------------------- wspólny styl
# Prompty są po angielsku – modele obrazów rozumieją je dokładniej niż polskie.
STYL = (
    "Single isolated building as a game asset for an isometric real-time tactics game. "
    "Strict isometric projection: camera at about 30 degrees elevation, rotated 45 degrees, "
    "two facades visible, no perspective distortion, parallel vertical lines. "
    "Pre-rendered 3D CGI look of classic PC strategy games from around the year 2000: "
    "slightly soft textures, crisp geometry, high detail, realistic weathered materials. "
    "Flat, even, overcast daylight: soft diffuse light, no hard shadows, no sun glare, "
    "no dramatic lighting. "
    "The building stands on a small, tight square of cracked grey pavement only. "
    "The whole object is isolated on a pure solid white background (#FFFFFF), "
    "with plenty of empty white margin on all sides; nothing touches the image edges; "
    "no sky, no horizon, no ground beyond the pavement square, no frame. "
)

EPOKA = (
    "Setting: a Polish city in the mid-1990s, post-communist, grey and neglected. "
)

# Model nie zna negatywnych promptów – zakazy trzeba napisać wprost.
ZAKAZY = (
    "The image must NOT contain: air conditioning units, CCTV or security cameras, "
    "smartphones, mobile phones, LED screens or LED signs, modern plastic signage, "
    "solar panels, modern cars, people, animals, text captions, watermarks, logos of real brands, "
    "UI elements, or a second building."
)

# ---------------------------------------------------------------- baza budynków
# klucz -> nazwa (PL), opis bryły (EN), mikrodetale lat 90. (EN, unikalne dla budynku)
BUDYNKI = {
    "blok_wielka_plyta": {
        "nazwa": "Blok z wielkiej płyty",
        "opis": "a dilapidated four-storey prefabricated concrete panel apartment block "
                "(Polish 'wielka płyta'), flat roof, two staircases with entrance canopies",
        "detale": [
            "clearly visible grid of concrete panel joints sealed with dark tar",
            "long rain streaks and rust stains running down from every balcony",
            "peeling pastel paint revealing grey concrete",
            "laundry drying on lines on several balconies",
            "old round satellite dishes bolted to balcony railings",
            "lace net curtains and wooden flower boxes with geraniums in windows",
            "a few balconies enclosed with mismatched corrugated plastic",
            "spray-painted football graffiti and tags on the ground floor",
            "rusty bars on small basement windows at ground level",
            "TV aerials and a lift machine room on the roof",
            "worn metal entrance doors with a handwritten paper notice",
        ],
    },
    "bar_piwny": {
        "nazwa": "Osiedlowy bar piwny",
        "opis": "a small single-storey neighbourhood beer bar pavilion from the 1970s, "
                "flat roof, large shop windows, a few plastic garden tables outside",
        "detale": [
            "faded hand-painted sign reading 'BAR PIWNY' above the windows",
            "white net curtains hanging halfway up the windows",
            "stacked plastic beer crates and aluminium kegs by the back door",
            "a faded beer parasol folded next to the plastic chairs",
            "cracked terrazzo steps at the entrance",
            "rusty steel roller shutter half pulled down on one window",
            "rain streaks under the flat roof edge and moss in the corners",
            "an overflowing metal litter bin and crushed cigarette butts",
            "graffiti tags on the side wall",
        ],
    },
    "kamienica_spozywczy": {
        "nazwa": "Kamienica ze sklepem spożywczym",
        "opis": "an old three-storey pre-war tenement house with a pitched tiled roof "
                "and a small grocery shop on the ground floor",
        "detale": [
            "large patches of fallen plaster exposing red brick",
            "faded painted sign 'SPOŻYWCZY' above the shop window",
            "shop window with stacked tins and a hand-written price card",
            "a wooden gateway into the courtyard, paint flaking off",
            "crumbling stucco cornices and soot-blackened window lintels",
            "rusty gutters and a broken downpipe with a water stain below",
            "old TV aerials and two crooked chimneys on the roof",
            "a few windows with net curtains, one window boarded up",
            "empty glass milk bottles in a crate by the shop door",
        ],
    },
    "dworzec_kolejowy": {
        "nazwa": "Dworzec kolejowy (PKP)",
        "opis": "a modernist concrete railway station hall from the 1970s with a "
                "dramatic folded concrete roof and large glazed walls, one platform canopy on the side",
        "detale": [
            "dirty glass panes, several replaced with plywood",
            "faded blue and white enamel station name board (fictional town)",
            "mechanical flap-style departure board visible through the glass",
            "concrete stained black with soot and rain streaks",
            "a row of two old payphone booths by the entrance",
            "pigeon droppings on ledges and a broken neon tube",
            "graffiti on the concrete pillars",
            "a rusty bicycle rack with one abandoned bicycle frame",
        ],
    },
    "kasy_stadionowe": {
        "nazwa": "Kasy stadionowe",
        "opis": "a small row of ticket booths at a 1990s football stadium gate, "
                "brick and concrete, with a tall rusty steel fence and turnstiles beside it",
        "detale": [
            "tiny ticket windows with scratched plexiglass and small speaking holes",
            "faded hand-painted sign 'KASY' and fixture posters peeling off the wall",
            "rusty steel turnstiles and barbed wire on top of the fence",
            "fan club scarf colours painted on the wall, chipped and faded",
            "football graffiti and stencils",
            "puddle stains, cigarette butts and torn tickets on the pavement",
            "a single old floodlight pole behind the booths",
        ],
    },
    "kiosk_ruchu": {
        "nazwa": "Kiosk Ruchu i budka z zapiekankami",
        "opis": "a small prefabricated newspaper kiosk next to a tiny fast-food booth "
                "selling 'zapiekanki' (Polish open baguette toasts)",
        "detale": [
            "kiosk walls covered with newspapers, magazines and lottery coupons behind glass",
            "small sliding sales window with a coin tray",
            "booth with a hand-written menu board 'ZAPIEKANKI' and a ketchup bottle on the counter",
            "steam stains and grease around the booth's vent pipe",
            "dented sheet metal, faded paint and rust at the bottom edges",
            "stickers and torn posters on the side walls",
            "a plastic crate used as a step by the window",
        ],
    },
    "garaze_blaszaki": {
        "nazwa": "Garaże blaszaki",
        "opis": "a row of five corrugated sheet-metal garages ('blaszaki') on bare ground, "
                "each a different faded colour",
        "detale": [
            "heavy rust patches and holes in the corrugated metal",
            "padlocks and welded hasps on the doors",
            "one garage door open showing old car tyres and tools",
            "football graffiti and tags sprayed across several doors",
            "weeds and puddles in front of the doors",
            "an old car battery and an oil canister on the ground",
            "a TV aerial bolted to one roof",
        ],
    },
    "kotlownia": {
        "nazwa": "Stara kotłownia",
        "opis": "an old brick district boiler house with a tall brick chimney, "
                "coal heap and a small conveyor",
        "detale": [
            "soot-blackened bricks and a cracked chimney with metal bands",
            "a big heap of coal and slag next to the wall",
            "rusty steel doors and small windows with broken panes",
            "rusty bars on basement windows",
            "insulated heating pipes wrapped in torn silver foil leaving the building",
            "white efflorescence and rain streaks on the brick",
            "a faded enamel sign with the plant number",
        ],
    },
    "magazyn": {
        "nazwa": "Magazyn",
        "opis": "a long single-storey industrial warehouse of grey concrete blocks with "
                "a corrugated asbestos-cement roof and a loading ramp",
        "detale": [
            "wavy grey asbestos-cement roof sheets with moss and cracks",
            "concrete loading ramp with chipped edges and wooden pallets",
            "large sliding steel door covered in rust",
            "small barred windows with dirty wired glass",
            "graffiti tags along the whole wall",
            "rain stains running down from the roof edge",
            "an old forklift pallet truck and a stack of empty crates",
        ],
    },
    "komisariat": {
        "nazwa": "Komisariat policji z lat 90.",
        "opis": "a modest two-storey 1970s police station building of grey plaster "
                "with a flat roof and a small car yard behind a fence",
        "detale": [
            "plain enamel sign 'KOMISARIAT POLICJI' with the white eagle emblem",
            "barred ground-floor windows and a steel entrance door",
            "a tall radio antenna mast on the roof (radio communication, no cameras)",
            "peeling grey plaster and damp stains near the ground",
            "a white and blue FSO Polonez police car and a blue Nysa van in the yard",
            "a payphone booth on the pavement nearby",
            "a flag holder above the entrance",
        ],
    },
    "bazar_szczeki": {
        "nazwa": "Bazar ze szczękami",
        "opis": "a small open-air market of folding sheet-metal market stalls ('szczęki') "
                "under faded plastic tarps",
        "detale": [
            "stalls with cheap clothes, cassette tapes and plastic toys",
            "faded striped tarps held with rope and bricks",
            "cardboard boxes and wooden fruit crates stacked between the stalls",
            "rusty hinged metal flaps of the stalls",
            "hand-written price cards in złoty",
            "puddles and litter on cracked asphalt",
        ],
    },
    "stacja_cpn": {
        "nazwa": "Stacja benzynowa CPN",
        "opis": "a small 1970s state petrol station with a flat canopy on thin columns, "
                "two old mechanical fuel pumps and a tiny glazed kiosk",
        "detale": [
            "faded orange and white canopy edge with the old 'CPN' lettering",
            "old mechanical pumps with rotating number counters",
            "oil stains on the concrete and a sand bucket by the pumps",
            "a hand-painted price board for petrol '94' and '86' and diesel",
            "a rusty air compressor stand for tyres",
            "dirty glass of the kiosk with net curtains",
        ],
    },
}


def zloz_prompt(klucz: str) -> str:
    b = BUDYNKI[klucz]
    detale = "; ".join(b["detale"])
    return (f"{STYL}{EPOKA}Subject: {b['opis']}. Details: {detale}. {ZAKAZY}")


# ---------------------------------------------------------------- API
def klient_openai():
    try:
        from openai import OpenAI
    except ImportError:
        sys.exit("Brak biblioteki openai: pip install openai")
    try:
        return OpenAI()                     # klucz z OPENAI_API_KEY
    except Exception as e:                  # np. brak klucza
        sys.exit(f"Nie mogę utworzyć klienta OpenAI: {e}\nUstaw zmienną OPENAI_API_KEY.")


def generuj(klient, prompt: str, model: str, rozmiar: str):
    """Zwraca (bajty_png, revised_prompt). Ponawia przy błędach przejściowych."""
    import openai

    przejsciowe = (openai.RateLimitError, openai.APIConnectionError,
                   openai.APITimeoutError, openai.InternalServerError)
    for proba in range(1, PROBY + 1):
        try:
            if model.startswith("dall-e"):
                r = klient.images.generate(model=model, prompt=prompt, size=rozmiar,
                                           quality="hd", style="natural", n=1,
                                           response_format="b64_json")
            else:  # gpt-image-1 i nowsze: zawsze zwraca base64
                r = klient.images.generate(model=model, prompt=prompt, size=rozmiar,
                                           quality="high", background="opaque", n=1)
            d = r.data[0]
            return base64.b64decode(d.b64_json), getattr(d, "revised_prompt", None)
        except przejsciowe as e:
            if proba == PROBY:
                raise
            czekaj = BACKOFF_S * 2 ** (proba - 1) + random.uniform(0, 5)
            print(f"    ! błąd przejściowy ({type(e).__name__}), próba {proba}/{PROBY}, "
                  f"czekam {czekaj:.0f} s")
            time.sleep(czekaj)
    raise RuntimeError("nieosiągalne")


# ---------------------------------------------------------------- wycinanie tła
def wytnij_tlo_pillow(img: Image.Image, prog: int = 28, wygladz: float = 1.0) -> Image.Image:
    """Usuwa jednolite białe tło zalewaniem od krawędzi.

    prog    – tolerancja koloru (0–255): ile piksel może odbiegać od bieli, by uznać go za tło.
    wygladz – promień rozmycia krawędzi maski (antyaliasing), 0 = ostre krawędzie.
    Białe fragmenty niepołączone z brzegiem obrazu (firanki, pranie) zostają.
    """
    rgb = img.convert("RGB")
    w, h = rgb.size
    # 1-pikselowa biała ramka gwarantuje, że tło to jeden spójny obszar wokół obiektu
    ramka = Image.new("RGB", (w + 2, h + 2), (255, 255, 255))
    ramka.paste(rgb, (1, 1))
    ZNACZNIK = (255, 0, 255)
    ImageDraw.floodfill(ramka, (0, 0), ZNACZNIK, thresh=prog)
    ramka = ramka.crop((1, 1, w + 1, h + 1))

    # maska: 0 tam, gdzie zalało (tło), 255 – obiekt
    roznica = ImageChops.difference(ramka, Image.new("RGB", (w, h), ZNACZNIK))
    maska = roznica.convert("L").point(lambda v: 255 if v > 0 else 0)
    maska = maska.filter(ImageFilter.MinFilter(3))            # zjedz jasną obwódkę (halo)
    if wygladz > 0:
        maska = maska.filter(ImageFilter.GaussianBlur(wygladz))

    out = rgb.convert("RGBA")
    out.putalpha(maska)
    bbox = maska.getbbox()
    return out.crop(bbox) if bbox else out


def wytnij_tlo_rembg(img: Image.Image) -> Image.Image:
    try:
        from rembg import remove
    except ImportError:
        sys.exit("Brak rembg: pip install rembg  (albo użyj --tlo pillow)")
    out = remove(img.convert("RGBA"))
    bbox = out.getbbox()
    return out.crop(bbox) if bbox else out


def zrob_sprite(sciezka: Path, metoda: str) -> Path:
    FOLDER_SPRITE.mkdir(parents=True, exist_ok=True)
    img = Image.open(sciezka)
    sprite = wytnij_tlo_rembg(img) if metoda == "rembg" else wytnij_tlo_pillow(img)
    cel = FOLDER_SPRITE / sciezka.name
    sprite.save(cel, optimize=True)
    return cel


# ---------------------------------------------------------------- manifest
def wczytaj_manifest() -> dict:
    if MANIFEST.exists():
        try:
            return json.loads(MANIFEST.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            print("  ! manifest.json uszkodzony – zaczynam nowy")
    return {}


def zapisz_manifest(m: dict):
    MANIFEST.write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")


# ---------------------------------------------------------------- główna pętla
def main():
    ap = argparse.ArgumentParser(description="Generator budynków z lat 90. do gry izometrycznej")
    ap.add_argument("--tylko", nargs="+", metavar="KLUCZ", help="generuj tylko te budynki")
    ap.add_argument("--warianty", type=int, default=1, help="ile wariantów każdego budynku")
    ap.add_argument("--model", default="dall-e-3", help="dall-e-3 (domyślnie) albo gpt-image-1")
    ap.add_argument("--rozmiar", default="1024x1024",
                    help="dall-e-3: 1024x1024, 1792x1024, 1024x1792; gpt-image-1: 1024x1024, 1536x1024, 1024x1536")
    ap.add_argument("--pauza", type=float, default=PAUZA_S, help="pauza między zapytaniami (s)")
    ap.add_argument("--tlo", choices=["pillow", "rembg", "brak"], default="pillow",
                    help="metoda wycinania białego tła")
    ap.add_argument("--nadpisz", action="store_true", help="generuj ponownie istniejące pliki")
    ap.add_argument("--tylko-tlo", action="store_true", help="nie generuj, tylko wytnij tło z plików w folderze")
    ap.add_argument("--sucho", action="store_true", help="wypisz prompty i zakończ")
    ap.add_argument("--lista", action="store_true", help="pokaż dostępne budynki")
    a = ap.parse_args()

    if a.lista:
        for k, b in BUDYNKI.items():
            print(f"  {k:22s} {b['nazwa']}")
        return

    klucze = a.tylko or list(BUDYNKI)
    zle = [k for k in klucze if k not in BUDYNKI]
    if zle:
        sys.exit(f"Nieznane budynki: {', '.join(zle)}. Użyj --lista.")

    FOLDER.mkdir(exist_ok=True)

    if a.tylko_tlo:
        pliki = sorted(p for p in FOLDER.glob("*.png"))
        for i, p in enumerate(pliki, 1):
            print(f"[{i}/{len(pliki)}] tło: {p.name}")
            print(f"    -> {zrob_sprite(p, 'pillow' if a.tlo == 'brak' else a.tlo)}")
        return

    zadania = [(k, w) for k in klucze for w in range(1, a.warianty + 1)]

    if a.sucho:
        for k in klucze:
            print(f"\n=== {k} ({BUDYNKI[k]['nazwa']}) – {len(zloz_prompt(k))} znaków\n{zloz_prompt(k)}")
        return

    klient = klient_openai()
    manifest = wczytaj_manifest()
    ok = pominiete = bledy = 0
    start = time.time()
    print(f"Model {a.model}, {len(zadania)} obrazów, pauza {a.pauza:.0f} s, folder {FOLDER.resolve()}")

    for i, (k, w) in enumerate(zadania, 1):
        nazwa = f"{k}_{w:02d}.png"
        sciezka = FOLDER / nazwa
        naglowek = f"[{i}/{len(zadania)}] {BUDYNKI[k]['nazwa']} (wariant {w})"
        if sciezka.exists() and not a.nadpisz:
            print(f"{naglowek}: już jest, pomijam")
            pominiete += 1
            continue

        print(f"{naglowek}: generuję...", flush=True)
        prompt = zloz_prompt(k)
        t0 = time.time()
        try:
            dane, revised = generuj(klient, prompt, a.model, a.rozmiar)
        except Exception as e:
            # np. BadRequestError (filtr treści, zła wielkość), AuthenticationError, wyczerpane próby
            bledy += 1
            print(f"    X nie udało się: {type(e).__name__}: {e}")
            if type(e).__name__ in ("AuthenticationError", "PermissionDeniedError"):
                sys.exit("    Błąd klucza API lub uprawnień – przerywam.")
        else:
            sciezka.write_bytes(dane)
            print(f"    zapisano {sciezka} ({len(dane) // 1024} KB, {time.time() - t0:.0f} s)")
            wpis = {"budynek": BUDYNKI[k]["nazwa"], "model": a.model, "rozmiar": a.rozmiar,
                    "prompt": prompt, "revised_prompt": revised,
                    "czas": datetime.now().isoformat(timespec="seconds")}
            if a.tlo != "brak":
                try:
                    wpis["sprite"] = str(zrob_sprite(sciezka, a.tlo))
                    print(f"    sprite: {wpis['sprite']}")
                except Exception as e:
                    print(f"    ! wycinanie tła nie wyszło: {e}")
            manifest[nazwa] = wpis
            zapisz_manifest(manifest)
            ok += 1

        if i < len(zadania):
            time.sleep(a.pauza)

    print(f"\nGotowe w {(time.time() - start) / 60:.1f} min: {ok} nowych, "
          f"{pominiete} pominiętych, {bledy} błędów.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nPrzerwano. Gotowe pliki zostają; ponowne uruchomienie pominie je.")
