"""Läufe auswerten: Einzellauf, Kennzahlen, vorgerechnete Werte und Zahlenformate (die Urteile stehen in `slk_urteile`).

Alles ohne Streamlit, damit App, Vorrechnen und Tests dieselben Funktionen benutzen.
Der Ablauf selbst ist der Baustein Landseite (`ts_land`) auf dem Kern der Reihe; hier steht nur, was die Seite daraus macht.
"""

import json
import math
from dataclasses import dataclass
from pathlib import Path

import slk_constants as C
import tk_anlage as an
import tk_masse as tm
import ts_land as vl
import ts_land_maass as vm
import ts_land_pruefer as vp

PRECOMPUTED = Path(__file__).resolve().parent / "precomputed.json"

# Felder der vorgerechneten Werte: Name → (Quelle in `ts_land_maass.kennzahlen`, Nachkommastellen beim Speichern; None = ungerundet)
FELDER = {
    "ganz": ("ganz", None),                    # Umschlag „ganz“: Container je Brücke und Stunde, bis die letzte Brücke fertig ist
    "g": ("g_ganz", 6),                        # Brückengrenze G: dasselbe Maß, wenn keine Brücke je wartet
    "kran": ("lkw_kran_s", None),              # Lkw: mittlere Wartezeit auf den Stapelkran (Sekunden)
    "kran95": ("lkw_kran_p95_s", 3),
    "verweil": ("lkw_verweil_s", 3),           # Lkw: Verweilzeit von der Ankunft bis zur Abfahrt
    "verweil95": ("lkw_verweil_p95_s", 3),
    "see": ("see_warten_s", 3),                # Schiffsaufträge: mittlere Wartezeit auf den Stapelkran
    "C": ("C_s", 3),                           # arbeitsgewichtete Kranwartezeit aller Aufträge
    "ausl_see": ("ausl_see", 5),               # Anteil der Zeit bis zum Schiffsende, in der der Kran Schiffsaufträge bearbeitet (Mittel der Blöcke)
    "ausl_land": ("ausl_land", 5),
    "n_lkw": ("n_lkw", None),
    "schlange": ("schlange_max", None),
}
MATRIX_ZUSTAENDE = ("S", "H", "L", "frei")     # Zustand des Krans: Schiffsauftrag arbeitet, hält mit Container, Landauftrag, frei
ALLE_FELDER = (*FELDER, "dauer_h", "funde", "status", *("ms_" + z for z in MATRIX_ZUSTAENDE), *("ml_" + z for z in MATRIX_ZUSTAENDE))
STATUS_OK, STATUS_VERKLEMMT, STATUS_FEHLER = 0, 1, 2


def anlage(betrieb: str, bauart: str, fahrzeuge: int) -> an.Anlage:
    """`fahrzeuge` zählt je Brücke; die Anlage bekommt die Summe über die drei Brücken als gemeinsamen Pool (alle übrigen Werte sind die Standardwerte des Kerns)."""
    return an.Anlage(variante=bauart, betrieb=betrieb, n_fahrzeuge=C.N_BRUECKEN * fahrzeuge)


def land(last: float, plaetze: int = C.PLAETZE, bay: int = 41, abholung: float = 0.5, **zusatz) -> vl.Land:
    return vl.Land(last=float(last), plaetze=plaetze, bay=bay, abholung=abholung, **zusatz)


def normiert(last, regel: str) -> tuple:
    """Bei Last 0 ist der Baustein aus: die Regel hat keine Wirkung und steht immer auf Ä, damit gleiche Läufe gleich heißen."""
    return (0, "A") if last == 0 else (int(last), regel)


def emp_von(plaetze: int, bay: int, abholung: float):
    """Die Empfindlichkeitsänderung, die zu diesen Landwerten gehört: "" (Standard), „E1“ …; None, wenn mehrere Werte vom Standard abweichen
    (dafür gibt es keine vorgerechneten Mittel)."""
    abweichung = [e for e, kw in C.EMPFINDLICHKEIT.items()
                  if (e in ("E1", "E2") and plaetze == kw["plaetze"]) or (e in ("E4", "E5") and abholung == kw["abholung"]) or (e == "E6" and bay == kw["bay"])]
    standard = plaetze == C.PLAETZE, bay == 41, abholung == 0.5
    if all(standard):
        return ""
    if sum(not s for s in standard) == 1 and len(abweichung) == 1:
        return abweichung[0]
    return None


# ------------------------------------------------------------------ Kennzahlen eines Laufs

def felder_aus(z: dict, erg, funde: int) -> dict:
    """Die Felder eines beendeten Laufs aus den Kennzahlen des Bausteins (`ts_land_maass.kennzahlen`)."""
    aus = {name: z.get(quelle) for name, (quelle, _) in FELDER.items()}
    for zustand in MATRIX_ZUSTAENDE:
        aus["ms_" + zustand] = z["matrix_see"][zustand]
        aus["ml_" + zustand] = z["matrix_lkw"][zustand] if "matrix_lkw" in z else None
    aus.update(dauer_h=erg.ende / 3_600_000, funde=funde, status=STATUS_OK)
    return aus


@dataclass
class Einzellauf:
    anlage: object
    land: object
    regel: str
    seed: int
    verklemmt: bool
    werte: dict | None              # ALLE_FELDER; bei einem verklemmten Lauf None
    fertigzeiten: list              # je Brücke die Fertigzeiten in ms (bei einem verklemmten Lauf nur die bis zum Stand)
    kopf: dict
    saetze: list
    stand_ms: int = 0               # Zeitpunkt des letzten Ereignisses
    szene: object = None
    funde: int = 0


def einzellauf(a: an.Anlage, l: vl.Land, regel: str, seed: int, pruefen: bool = False) -> Einzellauf:
    """Ein Lauf mit Protokoll. `pruefen`: den Protokollprüfer mit den Landsätzen darüberlaufen lassen (zählt die Funde)."""
    erg, t = vl.laufe(a, seed, l, regel, protokoll=True)
    je = _je_bruecke(erg, a)
    funde = len(vp.pruefe(erg.kopf, erg.saetze)) if pruefen else 0
    if erg.verklemmt:
        return Einzellauf(a, l, regel, seed, True, None, je, erg.kopf, erg.saetze, erg.ende, funde=funde)
    werte = felder_aus(vm.kennzahlen(t, erg), erg, funde)
    return Einzellauf(a, l, regel, seed, False, werte, je, erg.kopf, erg.saetze, erg.ende, funde=funde)


def _je_bruecke(erg, a):
    return tm.zeiten_je_bruecke(erg.fertig, a.n_bruecken)


def umschlag_ganz(je_bruecke, n_container: int) -> float:
    """Hauptmaß: Container je Brücke geteilt durch die Stunden, bis die LETZTE Brücke fertig ist."""
    return n_container / (max(z[-1] for z in je_bruecke) / 3_600_000)


# ------------------------------------------------------------------ vorgerechnete Werte

def schluessel(betrieb: str, bauart: str, fahrzeuge: int, last, regel: str, emp: str = "") -> str:
    last, regel = normiert(last, regel)
    return "%s|%s|%d|%d|%s|%s" % (betrieb, bauart, fahrzeuge, last, regel, emp)


def lade_precomputed(pfad: Path = PRECOMPUTED) -> dict:
    return json.loads(pfad.read_text(encoding="utf-8"))


def vorhanden(daten: dict, *args, **kw) -> bool:
    return schluessel(*args, **kw) in daten["zellen"]


def werte(daten: dict, betrieb: str, bauart: str, fahrzeuge: int, last, regel: str, feld: str = "ganz", emp: str = "") -> list:
    """Werte aller Zufalls-Seeds; verklemmte oder fehlgeschlagene Läufe stehen als None."""
    return daten["zellen"][schluessel(betrieb, bauart, fahrzeuge, last, regel, emp)][feld]


def beendet(w: list) -> list:
    return [x for x in w if x is not None]


def mittel(w) -> float:
    return sum(w) / len(w)


def mittel_beendet(w: list) -> float | None:
    b = beendet(w)
    return mittel(b) if b else None


def standardfehler(w) -> float:
    m = mittel(w)
    return math.sqrt(sum((x - m) ** 2 for x in w) / (len(w) - 1)) / math.sqrt(len(w))


@dataclass(frozen=True)
class Differenz:
    """Gepaarte Differenz a − b über die Zufalls-Seeds."""
    mittel: float
    se: float
    prozent: float          # mittel in Prozent des Mittels von `basis`
    n: int

    def deutlich(self, anteil_prozent: float = C.DEUTLICH_PROZENT, se: float = C.DEUTLICH_SE) -> bool:
        return self.prozent >= anteil_prozent and self.mittel >= se * self.se


def differenz(a: list, b: list, basis: list | None = None) -> Differenz:
    paare = [(x, y) for x, y in zip(a, b, strict=True) if x is not None and y is not None]
    d = [x - y for x, y in paare]
    ref = mittel([y for _, y in paare]) if basis is None else mittel(beendet(basis))
    return Differenz(mittel(d), standardfehler(d), 100 * mittel(d) / ref, len(d))


# ------------------------------------------------------------------ Darstellung von Zahlen

def komma(x: float, stellen: int = 1) -> str:
    return ("%.*f" % (stellen, x)).replace(".", ",")


def vorzeichen(x: float, stellen: int = 1) -> str:
    """Mit Vorzeichen und echtem Minus; was gerundet null ist, als ±0."""
    text = komma(abs(x), stellen)
    if float(text.replace(",", ".")) == 0:
        return "±" + text
    return ("+" if x > 0 else "−") + text


def tausend(x: float, stellen: int = 0) -> str:
    """Zahl mit Leerzeichen als Tausendertrenner (wie im Rest der Reihe: „7 020“) und Komma."""
    ganz, _, rest = komma(abs(x), stellen).partition(",")
    teile = []
    while len(ganz) > 3:
        teile.insert(0, ganz[-3:])
        ganz = ganz[:-3]
    teile.insert(0, ganz)
    return ("−" if x < 0 else "") + " ".join(teile) + ("," + rest if rest else "")
