#!/usr/bin/env python3
"""Fyller i kolumnen "Förekomster" ur namn.md och skriver resultatet till namn_full.md.

Kör:  python3 bygg_namn.py   (före bygg_index.py)

namn.md är källfilen: den redigeras för hand och läses av läsarna. I den står kolumnen
"Förekomster" tom på alla rader som har sökformer i backticks, så att filen hålls liten.
namn_full.md är samma fil med förekomsterna ifyllda; den visas i webbvisaren och ska inte
redigeras (den skrivs över varje gång).

Varje rad i en tabell som har en kolumn "Förekomster" och sökformer i backticks i
första kolumnen, t.ex. | `Blomqvist` `Blomquist` | … |, får Förekomster ifyllt med alla
träffar i volymer/*/transkriptioner/NNN.md, som `10457/005:27`.
Rader utan backticks i första kolumnen lämnas orörda (förekomsterna förs då in för hand i namn.md).

Sökningen görs i transkriptionens kodblock, rad för rad, sedan markeringar tagits bort
([ ] ? ⸌ ⸍ ~~), så att `Blomqvist` hittas även i [Blomqvist/Blomquist?]. Formen måste stå
som helt ord (inte inuti ett längre ord); en form som slutar med * är ett prefix
(`Illuk*` hittar Illukka, Illukan). Skiftläge spelar roll.
Ord som avstavats över radslut hittas inte – lägg i så fall till en sökform för delen.
"""
import re, pathlib

ROT = pathlib.Path(__file__).parent
NAMN = ROT / "namn.md"
FULL = ROT / "namn_full.md"
ORD = r"0-9A-Za-zÅÄÖåäöÉéÜü"
HUVUD = "*Skapas av `bygg_namn.py` ur namn.md – redigera inte här, ändringar skrivs över.*\n\n"


def rader():
    """(volym, bild, radnr, text) för alla transkriberade rader."""
    for p in sorted((ROT / "volymer").glob("*/transkriptioner/[0-9]*.md")):
        t = p.read_text("utf-8")
        if "## Dubbelläsning" not in t:  # utkast räknas inte (samma spärr som bygg_index.py)
            continue
        m = re.search(r"^## Transkription\s*\n```\n(.*?)^```", t, re.M | re.S)
        if not m:
            continue
        for r in m.group(1).splitlines():
            mm = re.match(r"^(\d+)\s{2,}(.*)$", r)
            if mm:
                text = re.sub(r"~~|[\[\]?⸌⸍]", "", mm.group(2))
                yield p.parent.parent.name, p.stem, int(mm.group(1)), text


ALLA = list(rader())


def forekomster(former):
    trf = []
    for f in former:
        if f.endswith("*"):  # prefix: `Illuk*` hittar Illukka, Illukan, Illukasta
            rx = re.compile(rf"(?<![{ORD}]){re.escape(f[:-1])}")
        else:
            rx = re.compile(rf"(?<![{ORD}]){re.escape(f)}" + (rf"(?![{ORD}])" if f[-1] not in ".:" else ""))
        trf += [(v, b, n) for v, b, n, t in ALLA if rx.search(t)]
    trf = sorted(set(trf))
    return ", ".join(f"{v}/{b}:{n}" for v, b, n in trf) if trf else "–"


kalla, full, kol, antal = [], [], None, 0
for r in NAMN.read_text("utf-8").splitlines():
    rk = rf = r
    if r.startswith("|"):
        c = [x.strip() for x in r.strip().strip("|").split("|")]
        if "Förekomster" in c:
            kol = c.index("Förekomster")
        elif kol is not None and not re.match(r"^\|[\s:|-]+\|?\s*$", r) and len(c) > kol:
            former = re.findall(r"`([^`]+)`", c[0])
            if former:
                c[kol] = ""
                rk = "| " + " | ".join(c) + " |"
                c[kol] = forekomster(former); antal += 1
                rf = "| " + " | ".join(c) + " |"
    else:
        kol = None
    kalla.append(rk); full.append(rf)

ny = "\n".join(kalla) + "\n"
if NAMN.read_text("utf-8") != ny:
    NAMN.write_text(ny, "utf-8")
FULL.write_text(HUVUD + "\n".join(full) + "\n", "utf-8")
print(f"namn_full.md: {antal} rader med förekomster ({len(ALLA)} transkriberade rader genomsökta); "
      f"namn.md {NAMN.stat().st_size // 1024} kB, namn_full.md {FULL.stat().st_size // 1024} kB")
