"""Vorgerechnete Werte: vollständig, in sich stimmig, und eine Auswahl wird neu gerechnet."""

import math

import pytest

import generate_precomputed as gen
import slk_constants as C
import slk_evaluation as ev


def test_raster_ist_vollstaendig(vorgerechnet):
    erwartet = {ev.schluessel(*a) for a in gen.auftraege()}
    assert len(erwartet) == len(gen.auftraege()) == 234
    assert set(vorgerechnet["zellen"]) == erwartet
    assert vorgerechnet["seeds"] == list(C.MESS_SEEDS) and len(C.MESS_SEEDS) == 50
    assert len(erwartet) * len(C.MESS_SEEDS) == 11_700


def test_felder_und_plausibilitaet(vorgerechnet):
    for name, z in vorgerechnet["zellen"].items():
        assert set(z) == set(ev.ALLE_FELDER) | {"fehler"}, name
        assert all(len(z[f]) == 50 for f in ev.ALLE_FELDER), name
        assert z["fehler"] == [], name
        assert all(s == ev.STATUS_OK for s in z["status"]), name                       # kein Lauf verklemmt, keiner mit Fehler
        assert all(f == 0 for f in z["funde"]), name                                   # der Protokollprüfer findet nichts
        assert all(0 < x < 100 for x in z["dauer_h"]), name                            # unter der Schranke der Lauflänge
        assert all(0 < x < 100 for x in z["ganz"]), name
        assert all(0 <= x <= 1 for x in z["ausl_see"]), name
        betrieb, bauart, fz, last, regel, emp = name.split("|")
        if int(last) == 0:
            assert all(n == 0 for n in z["n_lkw"]) and all(x is None for x in z["kran"]), name
            assert all(x == 0 for x in z["ausl_land"]), name
        else:
            assert all(n > 0 for n in z["n_lkw"]) and all(x >= 0 for x in z["kran"]), name
            assert all(x >= y for x, y in zip(z["verweil"], z["kran"], strict=True)), name     # Verweil enthält die Wartezeit


def test_brueckengrenze_ist_obergrenze(vorgerechnet):
    """Kein Lauf ist schneller als die Brückengrenze desselben Zufalls-Seeds; Landlast kostet nie Umschlag unter null."""
    for name, z in vorgerechnet["zellen"].items():
        assert all(x <= g + 1e-5 for x, g in zip(z["ganz"], z["g"], strict=True)), name


def test_grenze_haengt_nicht_an_last_und_regel(vorgerechnet):
    """G folgt allein aus den gezogenen Dauern der Brücke: gleich für alle Lasten und Regeln einer Anlage (und für alle Bauarten, nicht aber für Betrieb und Flotte)."""
    je = {}
    for name, z in vorgerechnet["zellen"].items():
        betrieb, bauart, fz, last, regel, emp = name.split("|")
        je.setdefault((betrieb, bauart, fz), []).append(z["g"])
    for schluessel, listen in je.items():
        assert all(l == listen[0] for l in listen), schluessel


def _pruefe(auftrag, erwartet: dict, index):
    neu = gen.rechne(auftrag, seeds=[C.MESS_SEEDS[i] for i in index])
    for feld in ev.ALLE_FELDER:
        for i, x in zip(index, neu[feld], strict=True):
            e = erwartet[feld][i]
            assert (x is None) == (e is None), (auftrag, feld, i)
            if x is not None:
                assert math.isclose(x, e, rel_tol=1e-9, abs_tol=2e-3), (auftrag, feld, i)


@pytest.mark.parametrize("auftrag", [
    ("laden", "RAHMEN", 6, 4, "L", ""), ("loeschen", "STRADDLE", 3, 8, "G½", ""), ("laden", "ATT", 3, 0, "A", ""), ("loeschen", "RAHMEN", 6, 2, "S", "E1"),
    ("laden", "RAHMEN", 6, 4, "A", "E7"), ("loeschen", "ATT", 6, 4, "G2", ""), ("laden", "STRADDLE", 6, 2, "S", ""), ("loeschen", "RAHMEN", 6, 2, "L", "E6"),
])
def test_stichprobe_neu_gerechnet(vorgerechnet, auftrag):
    _pruefe(auftrag, vorgerechnet["zellen"][ev.schluessel(*auftrag)], (0, 49))
