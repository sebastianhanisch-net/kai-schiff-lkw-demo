"""Mini-Instanz-Tests je Einheit des Bausteins Landseite (ts_land.py, LAND.md). Aufruf: python -B -m pytest -p no:cacheprovider test_ts_land.py
Die Tests stehen in der Quelle (kern_simpy/tests) und in jeder Demo, die den Baustein benutzt."""

import itertools
import math
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HIER.parent))

import pytest  # noqa: E402
import ts_land as vl  # noqa: E402
import ts_land_maass as vm  # noqa: E402
import ts_land_pruefer as vp  # noqa: E402

import tk_anlage as an  # noqa: E402
import tk_masse as tm  # noqa: E402
import tk_regeln as rg  # noqa: E402
import ts_sim  # noqa: E402

VARIANTEN = ("ATT", "RAHMEN", "STRADDLE")
NAMEN = ("fertig", "zuteilungen", "kranstarts", "eingelagert", "saetze", "ende", "verklemmt")


def anlage(variante="RAHMEN", betrieb="laden", fz=3, nc=60, **kw):
    return an.Anlage(n_fahrzeuge=3 * fz, variante=variante, betrieb=betrieb, n_container=nc, **kw)


# ------------------------------------------------------------------ Abschaltung = Kern

@pytest.mark.parametrize("variante", VARIANTEN)
@pytest.mark.parametrize("betrieb", ("laden", "loeschen"))
def test_last_null_ist_der_kern(variante, betrieb):
    a = anlage(variante, betrieb)
    for seed in (5000, 5001):
        alt = ts_sim.laufe(a, seed, rg.Einfach(), protokoll=True)
        for regel in vl.REGELN:
            neu, t = vl.laufe(a, seed, vl.Land(last=0.0), regel, protokoll=True)
            for name in NAMEN:
                assert getattr(neu, name) == getattr(alt, name), (regel, name)
            assert t.n_lkw == 0


# ------------------------------------------------------------------ Ankunftsstrom

def test_umkehrung_flach_und_profil():
    assert vl.umkehrung(6.0, 3.0, ((0.0, 1.0),)) == 2.0
    spitze = ((0.0, 0.75), (4.0, 2.25), (6.0, 0.75))
    # erwartete Ankünfte bis Stunde 12 sind 12 · last (Mittel 1,00)
    assert abs(vl.umkehrung(12 * 2.0, 2.0, spitze) - 12.0) < 1e-12
    # Stufengrenzen: 4 h · 0,75 · last, dann 2 h · 2,25 · last
    assert vl.umkehrung(4 * 0.75 * 2.0, 2.0, spitze) == 4.0
    assert abs(vl.umkehrung(4 * 0.75 * 2.0 + 2 * 2.25 * 2.0, 2.0, spitze) - 6.0) < 1e-12
    werte = [vl.umkehrung(e / 10.0, 2.0, spitze) for e in range(400)]
    assert all(a < b for a, b in zip(werte, werte[1:]))


def test_strom_daten_und_unabhaengigkeit():
    s = vl.lkw_strom(5000, 2, 4.0, ((0.0, 1.0),), 0.5, 800)
    zeiten = [x[0] for x in s]
    assert zeiten == sorted(zeiten) and len(s) == 800
    assert all(1 <= b <= 40 and 0 <= r <= 9 and 1 <= l <= 4 for _, _, b, r, l in s)
    assert 0.4 < sum(x[1] for x in s) / 800 < 0.6
    assert s != vl.lkw_strom(5000, 3, 4.0, ((0.0, 1.0),), 0.5, 800)          # Block ändert den Strom
    assert s != vl.lkw_strom(5001, 2, 4.0, ((0.0, 1.0),), 0.5, 800)
    # Last 8 hat dieselben Zufallszahlen wie Last 4, die Zeiten sind halbiert (bis auf Rundung)
    s8 = vl.lkw_strom(5000, 2, 8.0, ((0.0, 1.0),), 0.5, 800)
    assert [x[1:] for x in s8] == [x[1:] for x in s]
    assert all(abs(2 * a[0] - b[0]) <= 1 for a, b in zip(s8, s))


def test_strom_mittlere_rate():
    n = sum(len([x for x in vl.lkw_strom(seed, j, 4.0, ((0.0, 1.0),), 0.5, 800) if x[0] <= 10 * 3_600_000])
            for seed in range(5000, 5030) for j in range(6))
    erwartet = 30 * 6 * 4.0 * 10
    assert abs(n - erwartet) < 4 * math.sqrt(erwartet)                        # Poisson, 4 Standardabweichungen


def test_land_pruefung_der_eingaben():
    with pytest.raises(ValueError):
        vl.Land(last=-1)
    with pytest.raises(ValueError):
        vl.Land(plaetze=0)
    with pytest.raises(ValueError):
        vl.Land(profil=((0.0, 0.0),))
    with pytest.raises(ValueError):
        vl.LandVerfahren("X")


# ------------------------------------------------------------------ Vorrangregeln (Handfall der Wahl)

def _wahl(regel, schiff_wartet, land_wartet, jetzt=100_000):
    v = vl.LandVerfahren(regel)
    v.start(anlage())
    s = rg.Auftrag(jetzt - schiff_wartet, 0, 5)
    s2 = rg.Auftrag(jetzt - schiff_wartet + 1000, 1, 2)
    l = rg.Auftrag(jetzt - land_wartet, 3, 7)
    lage = rg.Lage(jetzt, (), (), ())
    return v.kran(lage, 0, (s2, l, s)), s, l


@pytest.mark.parametrize("regel, land", [("S", False), ("G½", False), ("A", True), ("G2", True), ("L", True)])
def test_wahl_schiff_wartet_40_land_70(regel, land):
    wahl, s, l = _wahl(regel, 40_000, 70_000)
    assert wahl == (l if land else s)


def test_wahl_gleichstand_geht_an_das_schiff():
    wahl, s, l = _wahl("G2", 40_000, 20_000)          # 1 · 40 gegen 2 · 20
    assert wahl == s
    wahl, s, l = _wahl("G½", 20_000, 40_000)          # 2 · 20 gegen 1 · 40
    assert wahl == s
    wahl, s, l = _wahl("A", 30_000, 30_000)           # gleich alt: Schiff (kleinere "Brücke")
    assert wahl == s


def test_wahl_ohne_eine_klasse_ist_k1():
    v = vl.LandVerfahren("L")
    v.start(anlage())
    a, b = rg.Auftrag(10, 1, 3), rg.Auftrag(5, 2, 9)
    assert v.kran(rg.Lage(100, (), (), ()), 0, (a, b)) == min(a, b)
    c, d = rg.Auftrag(10, 3, 3), rg.Auftrag(5, 3, 9)
    assert v.kran(rg.Lage(100, (), (), ()), 0, (c, d)) == d


# ------------------------------------------------------------------ Dauern eines Landauftrags (Handrechnung mit eigenen Formeln)

def strecke(d, v, a):
    return 0.0 if d <= 0 else (d / v + v / a if d >= v * v / a else 2.0 * math.sqrt(d / a))


def ms(s):
    return int(math.floor(s * 1000.0 + 0.5))


def kfahrt(p, q):
    return ms(max(strecke(6.5 * abs(p[0] - q[0]), 4.0, 0.4), strecke(2.8 * abs(p[1] - q[1]), 1.0, 0.3)))


def greif(h):
    d = 13.0 - h
    return ms(strecke(d, 1.2, 0.5) + 2.0 + strecke(d, 0.6, 0.35))


def test_handfall_zwei_lkw_ein_block():
    a = an.Anlage(n_fahrzeuge=1, variante="RAHMEN", betrieb="laden", n_bruecken=1, n_bloecke=1, n_container=1)
    fest = (((2_000_000, True, 10, 3, 2), (2_100_000, False, 5, 8, 4)),)
    erg, t = vl.laufe(a, 5000, vl.Land(last=1.0, ende=3_000_000, fest=fest), "A", protokoll=True)
    assert not erg.verklemmt and not vp.pruefe(erg.kopf, erg.saetze)
    zone = (41, 0)
    # Lkw 0: Abholung bei (10, 3), Lage 2; der Kran steht nach dem Schiff in (0, 0)
    teil1 = kfahrt((0, 0), (10, 3)) + greif(2.6) + kfahrt((10, 3), zone)
    teil2 = 30_000 + greif(1.5)
    e0 = 2_000_000 + teil1 + teil2
    assert t.kranlog[0][-2][:3] == (2_000_000, e0, "L") and t.lkw[0][5:] == [2_000_000, 2_000_000, e0]
    # Lkw 1: Anlieferung bei (5, 8), Lage 4; beginnt, wenn der Kran frei ist (e0), von der Landzone aus
    t1 = 30_000 + greif(1.5)
    t2 = kfahrt(zone, (5, 8)) + greif(3 * 2.6)
    assert t.kranlog[0][-1][:3] == (e0, e0 + t1 + t2, "L")
    assert t.lkw[1][5:] == [2_100_000, 2_100_000, e0 + t1]               # fährt am Ende von Teil 1 ab
    assert t.kranlog[0][-1][6] == zone                                    # Kranstand beim Beginn
    assert t.kranstarts[-1] == (e0, 0, 1, 1)                              # Landauftrag: „Brücke“ = n_bruecken, Container = Lkw-Nummer


def test_landzone_bay0_spart_den_wechsel():
    a = an.Anlage(n_fahrzeuge=1, variante="RAHMEN", betrieb="laden", n_bruecken=1, n_bloecke=1, n_container=1)
    fest = (((2_000_000, True, 10, 3, 2),),)
    _, t = vl.laufe(a, 5000, vl.Land(last=1.0, ende=3_000_000, fest=fest, bay=0), "A")
    teil1 = kfahrt((0, 0), (10, 3)) + greif(2.6) + kfahrt((10, 3), (0, 0))
    assert t.kranlog[0][-1][1] == 2_000_000 + teil1 + 30_000 + greif(1.5)


# ------------------------------------------------------------------ Landplätze

def test_landplaetze_und_schlange_in_ankunftsfolge():
    a = an.Anlage(n_fahrzeuge=1, variante="RAHMEN", betrieb="laden", n_bruecken=1, n_bloecke=1, n_container=1)
    fest = (tuple((2_000_000 + 10 * i, True, 10, 3, 2) for i in range(5)),)
    erg, t = vl.laufe(a, 5000, vl.Land(last=1.0, ende=3_000_000, fest=fest, plaetze=2), "A", protokoll=True)
    assert not vp.pruefe(erg.kopf, erg.saetze)
    plaetze = sorted(v[6] for v in t.lkw.values())
    assert plaetze[:2] == [2_000_000, 2_000_010]                           # zwei Plätze sofort
    assert [v[6] for _, v in sorted(t.lkw.items())] == sorted(v[6] for v in t.lkw.values())   # Platzfolge = Ankunftsfolge
    # der dritte bekommt den Platz, wenn der erste fertig ist (Abholung: am Ende des Auftrags)
    assert t.lkw[2][6] == t.lkw[0][7]


# ------------------------------------------------------------------ Entkopplung und Aufzeichnung

@pytest.mark.parametrize("variante, betrieb", [("RAHMEN", "laden"), ("ATT", "laden"), ("STRADDLE", "loeschen"), ("ATT", "loeschen")])
def test_ohne_kranzeit_aendert_die_landlast_die_seeseite_nicht(variante, betrieb):
    a = anlage(variante, betrieb, kranzeit_null=True)
    for seed in (5000, 5001):
        alt = ts_sim.laufe(a, seed, rg.Einfach())
        for regel in ("S", "L"):
            neu, t = vl.laufe(a, seed, vl.Land(last=8.0), regel)
            assert t.n_lkw > 0
            assert sorted(neu.fertig) == sorted(alt.fertig)


@pytest.mark.parametrize("variante, betrieb", [("ATT", "laden"), ("RAHMEN", "laden"), ("ATT", "loeschen")])
def test_aufzeichnung_gegen_das_protokoll(variante, betrieb):
    a = anlage(variante, betrieb, nc=80)
    erg, t = vl.laufe(a, 5000, vl.Land(last=4.0), "A", protokoll=True)
    # Beginn und Ende der Schiffsaufträge im Protokoll gegen das kranlog
    beginn, ende, zone, setz = {}, {}, {}, {}
    for s in erg.saetze:
        if s[0] == "kran_a":
            beginn[s[2:5]] = s[1]
        elif s[0] == "kran_e":
            ende[s[2:5]] = s[1]
        elif s[0] == "kran_zone":
            zone[s[2:5]] = s[1]
        elif s[0] == "kran_setz":
            setz[s[2:5]] = s[1]
    for j in range(a.n_bloecke):
        for b0, e0, art, bereit, b, k, stand in t.kranlog[j]:
            if art == "S":
                assert (beginn[(j, b, k)], ende[(j, b, k)]) == (b0, e0)
        halt = sum(e - b for b, e, z in vm.segmente(t, j) if z == "H")
        soll = sum(setz[(jj, b, k)] - zone[(jj, b, k)] for (jj, b, k) in zone if jj == j) if setz else 0
        assert halt == soll


def test_kennzahlen_summen():
    a = anlage("ATT", "laden", nc=120)
    erg, t = vl.laufe(a, 5000, vl.Land(last=4.0), "S")
    z = vm.kennzahlen(t, erg)
    assert not z["verklemmt"] and z["n_lkw"] == t.n_lkw and z["n_see"] == a.n_bruecken * a.n_container
    for m, n in (("matrix_see", z["n_see"]), ("matrix_lkw", z["n_lkw"])):
        assert all(v >= 0 for v in z[m].values())
    # Zerlegung der Kranwartezeit ergibt die Kranwartezeit
    assert abs(sum(z["matrix_see"].values()) - z["see_warten_s"]) < 1e-6
    assert abs(sum(z["matrix_lkw"].values()) - z["lkw_kran_s"]) < 1e-6
    assert z["lkw_verweil_s"] >= z["lkw_platz_s"] + z["lkw_kran_s"] - 1e-9
    assert 0 < z["ausl_see"] <= 1 and 0 < z["ausl_land"] <= 1 and z["ausl_max"] <= 1.0000001
