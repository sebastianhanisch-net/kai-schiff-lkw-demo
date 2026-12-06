"""Orakel: Fahrzeit des Krans, Landdauern, Umschlag „ganz“, Brückengrenze G, die Vorrangregeln und die Lkw-Kennzahlen auf einem zweiten Rechenweg.

Alles hier ist aus KERN.md (Zeit und Geometrie) und LAND.md neu hingeschrieben: eigene Fahr- und Greifformeln, ein eigener Zähler für den Stand des Krans und eigene
Entscheidungen der fünf Regeln, jeweils allein aus den Sätzen des Ablaufprotokolls; Kennzahlen aus den Sätzen der Lkw und der Fertigmeldungen statt aus der Auswertung
der Demo. Aus der Demo wird nur gelesen, was geprüft werden soll. Last 0 wird gegen den Kern (`ts_sim`) gehalten, Satz für Satz.
"""

import math

import pytest

import slk_constants as C
import slk_evaluation as ev
import tk_anlage as an
import ts_land as vl
import ts_sim

H = 3_600_000


# ------------------------------------------------------------------ eigene Formeln (KERN.md, Abschnitt 2)

def _runde(sekunden):
    return int(math.floor(sekunden * 1000.0 + 0.5))


def _zeit(d, v, a):
    """Sekunden für d Meter bei Höchsttempo v und Beschleunigung a, aus Halbzeit und Dreieck hingeschrieben."""
    if d <= 0:
        return 0.0
    if d >= v * v / a:
        return d / v + v / a
    return 2.0 * math.sqrt(d / a)


def kranfahrt(von, nach):
    """Beide Achsen gleichzeitig: Längs (Bay, 6,5 m) mit 4 m/s und 0,4 m/s², quer (Reihe, 2,8 m) mit 1 m/s und 0,3 m/s²; die langsamere Achse bestimmt die Zeit."""
    return _runde(max(_zeit(abs(von[0] - nach[0]) * 6.5, 4.0, 0.4), _zeit(abs(von[1] - nach[1]) * 2.8, 1.0, 0.3)))


def greifen(hoehe):
    """Aufnehmen oder Absetzen in der Höhe: leer hinunter (1,2 m/s, 0,5 m/s²), 2 s Greifen, beladen hinauf (0,6 m/s, 0,35 m/s²); Hubweg von 13 m herab."""
    d = 13.0 - hoehe
    return _runde(_zeit(d, 1.2, 0.5) + 2.0 + _zeit(d, 0.6, 0.35))


def stapel(lage):
    return (lage - 1) * 2.6


def landdauer(abholung, stand, bay, reihe, lage, zone_bay, positionieren=30_000):
    """(Teil 1, Teil 2) eines Landauftrags nach LAND.md, Abschnitt 4."""
    zone, ort = (zone_bay, 0), (bay, reihe)
    if abholung:
        return kranfahrt(stand, ort) + greifen(stapel(lage)) + kranfahrt(ort, zone), positionieren + greifen(1.5)
    return kranfahrt(stand, zone) + positionieren + greifen(1.5), kranfahrt(zone, ort) + greifen(stapel(lage))


def test_formeln_von_hand():
    """Längs 65 m (≥ 40 m: Höchsttempo wird erreicht): 65/4 + 4/0,4 = 26,25 s, quer 8,4 m: 8,4/1 + 1/0,3 = 11,73 s; die längere gilt."""
    assert kranfahrt((0, 0), (10, 3)) == 26_250
    assert kranfahrt((5, 2), (5, 2)) == 0
    assert kranfahrt((0, 0), (1, 0)) == _runde(2.0 * math.sqrt(6.5 / 0.4))            # kurzer Weg: nur Dreieck, 8,06 s
    """Greifen bei Höhe 0: Hub 13 m: leer 13/1,2 + 1,2/0,5 = 13,233 s, 2 s Greifen, beladen 13/0,6 + 0,6/0,35 = 23,381 s: zusammen 38,614 s."""
    assert greifen(0.0) == 38_614
    assert stapel(3) == pytest.approx(5.2)


def test_formeln_gleich_kern():
    for a in range(0, 42, 3):
        for b in range(0, 42, 5):
            for r0, r1 in ((0, 0), (0, 9), (4, 7)):
                assert an.kran_fahrt((a, r0), (b, r1)) == kranfahrt((a, r0), (b, r1))
    for lage in range(1, 5):
        assert an.greifzeit(an.stapelhoehe(lage)) == greifen(stapel(lage))
    assert an.greifzeit(an.HOEHE_ATT) == greifen(1.5)


# ------------------------------------------------------------------ Last 0 gleich Kern

NAMEN = ("fertig", "zuteilungen", "kranstarts", "eingelagert", "saetze", "ende", "verklemmt")


@pytest.mark.parametrize("betrieb", C.BETRIEBE)
@pytest.mark.parametrize("bauart", C.BAUARTEN)
def test_last_null_ist_der_kern_in_der_auswertung(betrieb, bauart):
    a = an.Anlage(variante=bauart, betrieb=betrieb, n_fahrzeuge=9, n_container=80)
    kern = ts_sim.laufe(a, 8000, protokoll=True)
    for regel in C.REGELN:
        neu = ev.einzellauf(a, ev.land(0), regel, 8000)
        assert neu.saetze == kern.saetze and neu.stand_ms == kern.ende and neu.verklemmt == kern.verklemmt
        assert neu.werte["n_lkw"] == 0 and neu.werte["kran"] is None            # keine Lkw, keine Lkw-Kennzahl
    erg, t = vl.laufe(a, 8001, vl.Land(last=0.0), "L")
    alt = ts_sim.laufe(a, 8001)
    assert all(getattr(erg, n) == getattr(alt, n) for n in NAMEN if n != "saetze") and t.n_lkw == 0


# ------------------------------------------------------------------ Landdauern, Kranstand, Abfahrt am Protokoll

def _lkw_aus_protokoll(lauf):
    """Je Lkw die Zeiten aus den Sätzen; dazu der Stand des Krans, den ein eigener Zähler führt (Laden: nach einem Schiffsauftrag an der Übergabezone (0, 0);
    Löschen: an der Stapelposition des Containers; nach einem Landauftrag an der Landzone bzw. an der Stapelposition des Lkw-Containers)."""
    kopf, a = lauf.kopf, lauf.anlage
    zone = (kopf["land"]["bay"], 0)
    pos = {j: (0, 0) for j in range(a.n_bloecke)}
    lkw, funde = {}, []
    for s in lauf.saetze:
        art, t = s[0], s[1]
        if art == "lkw_an":
            lkw[s[3]] = {"j": s[2], "abholung": s[4] == "abholung", "bay": s[5], "reihe": s[6], "lage": s[7], "a": t}
        elif art == "lkw_platz":
            lkw[s[3]]["p"] = t
        elif art == "kran_e":
            j, b, k = s[2], s[3], s[4]
            pos[j] = (0, 0) if a.laden else (kopf["bay"][b][k], kopf["reihe"][b][k])
        elif art == "land_a":
            j, n = s[2], s[3]
            d = lkw[n]
            if (s[4], s[5]) != pos[j]:
                funde.append(("Stand des Krans", n, (s[4], s[5]), pos[j]))
            d.update(s=t, stand=pos[j])
        elif art == "land_t1":
            lkw[s[3]]["t1"] = t
        elif art == "land_e":
            j, n = s[2], s[3]
            d = lkw[n]
            d["e"] = t
            pos[j] = zone if d["abholung"] else (d["bay"], d["reihe"])
        elif art == "land_weg":
            lkw[s[3]]["w"] = t
    return lkw, funde


@pytest.mark.parametrize("betrieb", C.BETRIEBE)
@pytest.mark.parametrize("bauart", C.BAUARTEN)
@pytest.mark.parametrize("bay", (41, 0))
def test_landdauern_stand_und_abfahrt(betrieb, bauart, bay):
    a = an.Anlage(variante=bauart, betrieb=betrieb, n_fahrzeuge=9, n_container=100)
    lauf = ev.einzellauf(a, ev.land(6, bay=bay), "A", 8003)
    assert not lauf.verklemmt
    lkw, funde = _lkw_aus_protokoll(lauf)
    assert funde == [] and len(lkw) > 50
    for n, d in lkw.items():
        t1, t2 = landdauer(d["abholung"], d["stand"], d["bay"], d["reihe"], d["lage"], bay)
        assert d["t1"] - d["s"] == t1, (n, "Teil 1")
        assert d["e"] - d["t1"] == t2, (n, "Teil 2")
        assert d["w"] == (d["e"] if d["abholung"] else d["t1"]), (n, "Abfahrt")
        assert d["a"] <= d["p"] <= d["s"] and d["w"] >= d["s"], n
    gemischt = {d["abholung"] for d in lkw.values()}
    assert gemischt == {True, False}


def test_landplaetze_nie_ueberbelegt():
    a = an.Anlage(variante=an.RAHMEN, betrieb="laden", n_fahrzeuge=9, n_container=100)
    for plaetze in (1, 2, 4):
        lauf = ev.einzellauf(a, ev.land(8, plaetze=plaetze), "S", 8004)
        lkw, _ = _lkw_aus_protokoll(lauf)
        ereignisse = sorted([(d["p"], 1, d["j"]) for d in lkw.values()] + [(d["w"], 0, d["j"]) for d in lkw.values()])     # bei gleicher Zeit zuerst die Abfahrten
        belegt = [0] * a.n_bloecke
        for _, plus, j in ereignisse:
            belegt[j] += 1 if plus else -1
            assert 0 <= belegt[j] <= plaetze


# ------------------------------------------------------------------ Umschlag „ganz“ und Brückengrenze G aus dem Protokoll

@pytest.mark.parametrize("betrieb,bauart,last,regel", [("laden", an.RAHMEN, 4, "L"), ("loeschen", an.ATT, 2, "S"), ("laden", an.STRADDLE, 0, "A"), ("loeschen", an.RAHMEN, 8, "G½")])
def test_ganz_und_brueckengrenze_aus_dem_protokoll(betrieb, bauart, last, regel):
    nc = 120
    a = an.Anlage(variante=bauart, betrieb=betrieb, n_fahrzeuge=9, n_container=nc)
    lauf = ev.einzellauf(a, ev.land(last), regel, 8005)
    fertig = {}
    for s in lauf.saetze:
        if s[0] == "fertig":
            fertig.setdefault(s[2], []).append(s[1])
    assert all(len(fertig[b]) == nc for b in range(3))
    ganz = nc / (max(max(f) for f in fertig.values()) / H)
    assert lauf.werte["ganz"] == pytest.approx(ganz, rel=1e-12)
    # G: Summe der gezogenen Schiffsdauern je Brücke plus 30 s Übergabe je Container, nichts wartet
    g = nc / (max(sum(lauf.kopf["schiff_ms"][b]) + nc * 30_000 for b in range(3)) / H)
    assert lauf.werte["g"] == pytest.approx(g, abs=1e-6)                       # gespeichert wird G auf 6 Stellen gerundet
    assert ganz <= g + 1e-9


# ------------------------------------------------------------------ die fünf Regeln am Protokoll (nur wo beide Klassen wählbar sind)

def _soll(regel, wahlbar, jetzt):
    """Gewählter Auftrag nach LAND.md, Abschnitt 5; Aufträge als (Klasse, bereit, Brücke, Container)."""
    schiff = [x for x in wahlbar if x[0] == "S"]
    land = [x for x in wahlbar if x[0] == "L"]
    if not schiff or not land:
        return min(wahlbar, key=lambda x: (x[1], x[2], x[3]))
    s, l = min(schiff, key=lambda x: (x[1], x[2], x[3])), min(land, key=lambda x: (x[1], x[2], x[3]))
    if regel == "S":
        return s
    if regel == "L":
        return l
    if regel == "A":
        return min(wahlbar, key=lambda x: (x[1], x[2], x[3]))
    p, q = (2, 1) if regel == "G½" else (1, 2)
    return l if q * (jetzt - l[1]) > p * (jetzt - s[1]) else s


@pytest.mark.parametrize("regel", C.REGELN)
def test_regeln_am_protokoll(regel):
    a = an.Anlage(variante=an.RAHMEN, betrieb="loeschen", n_fahrzeuge=9, n_container=120)
    lauf = ev.einzellauf(a, ev.land(6), regel, 8006)
    zahl = beide = 0
    for s in lauf.saetze:
        if s[0] != "land_wahl":
            continue
        wahl, wahlbar = tuple(s[3]), [tuple(x) for x in s[4]]
        zahl += 1
        assert wahl == _soll(regel, wahlbar, s[1]), (regel, s[1])
        beide += any(x[0] == "L" for x in wahlbar) and any(x[0] == "S" for x in wahlbar)
    assert zahl > 50 and beide == zahl                                      # land_wahl wird nur bei beiden Klassen geschrieben


def test_regeln_geben_verschiedene_laeufe():
    """Sonst wäre der Regler „Vorrang“ nur ein Name: Die Reihenfolge der Umschläge bei Last 8 ist S > G½ > Ä > G2 > L (Laden, Rahmen, 6 Fahrzeuge, ein Zufalls-Seed)."""
    a = ev.anlage("laden", "RAHMEN", 6)
    ganz = [ev.einzellauf(a, ev.land(8), r, 8007).werte["ganz"] for r in C.REGELN]
    assert ganz == sorted(ganz, reverse=True) and len(set(ganz)) == 5


# ------------------------------------------------------------------ Kennzahlen der Lkw aus den Sätzen

@pytest.mark.parametrize("betrieb,regel", [("laden", "S"), ("loeschen", "L"), ("loeschen", "A")])
def test_lkw_kennzahlen_zweiter_weg(betrieb, regel):
    a = ev.anlage(betrieb, "STRADDLE", 3)
    lauf = ev.einzellauf(a, ev.land(4), regel, 8008)
    lkw, _ = _lkw_aus_protokoll(lauf)
    n = len(lkw)
    assert lauf.werte["n_lkw"] == n
    kran = [(d["s"] - d["p"]) / 1000 for d in lkw.values()]                      # Landauftrag ist bereit, sobald der Lkw einen Platz hat
    verweil = sorted((d["w"] - d["a"]) / 1000 for d in lkw.values())
    assert lauf.werte["kran"] == pytest.approx(sum(kran) / n)
    assert lauf.werte["verweil"] == pytest.approx(sum(verweil) / n, abs=1e-3)
    assert lauf.werte["verweil95"] == pytest.approx(verweil[math.ceil(0.95 * n) - 1], abs=1e-3)       # 95. Perzentil: der ceil(0,95 · n)-te Wert
    assert lauf.funde == 0 and ev.STATUS_OK == lauf.werte["status"]
