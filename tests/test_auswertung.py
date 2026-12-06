"""Kennzahlen, Schlüssel und Zahlenformate an von Hand nachrechenbaren Fällen."""

import math

import pytest

import slk_constants as C
import slk_evaluation as ev
import tk_anlage as an
import ts_sim


def test_hauptmass_zaehlt_bis_zur_letzten_bruecke():
    je = [[3_600_000, 7_200_000], [3_600_000, 14_400_000], [3_600_000, 10_800_000]]
    assert ev.umschlag_ganz(je, 2) == pytest.approx(2 / 4)


def test_anlage_zaehlt_den_pool_aus_drei_bruecken():
    a = ev.anlage("loeschen", an.ATT, 6)
    assert (a.n_bruecken, a.n_fahrzeuge, a.plaetze_block, a.n_container, a.betrieb, a.variante) == (3, 18, 4, 500, "loeschen", an.ATT)


def test_normiert():
    assert ev.normiert(0, "S") == (0, "A") and ev.normiert(0, "L") == (0, "A")
    assert ev.normiert(4, "G½") == (4, "G½") and ev.normiert(8.0, "L") == (8, "L")


def test_land_ist_die_landeingabe_des_bausteins():
    l = ev.land(4)
    assert (l.last, l.plaetze, l.bay, l.abholung, l.positionieren_ms) == (4.0, 4, 41, 0.5, 30_000)
    assert ev.land(2, 1, 0, 1.0).plaetze == 1


def test_emp_von():
    assert ev.emp_von(4, 41, 0.5) == ""
    assert ev.emp_von(1, 41, 0.5) == "E1" and ev.emp_von(2, 41, 0.5) == "E2"
    assert ev.emp_von(4, 41, 0.0) == "E4" and ev.emp_von(4, 41, 1.0) == "E5"
    assert ev.emp_von(4, 0, 0.5) == "E6"
    assert ev.emp_von(1, 41, 0.0) is None and ev.emp_von(2, 0, 0.5) is None          # zwei Abweichungen: nicht vorgerechnet


def test_schluessel_und_zugriff():
    assert ev.schluessel("laden", "RAHMEN", 6, 4, "L") == "laden|RAHMEN|6|4|L|"
    assert ev.schluessel("laden", "RAHMEN", 6, 0, "S") == "laden|RAHMEN|6|0|A|"                 # ohne Landlast ohne Wirkung der Regel
    assert ev.schluessel("loeschen", "ATT", 3, 8, "G½", "E3") == "loeschen|ATT|3|8|G½|E3"
    daten = {"zellen": {"laden|RAHMEN|6|4|L|": {"ganz": [1.0, None]}}}
    assert ev.vorhanden(daten, "laden", "RAHMEN", 6, 4, "L") and not ev.vorhanden(daten, "laden", "RAHMEN", 6, 4, "S")
    assert ev.werte(daten, "laden", "RAHMEN", 6, 4, "L") == [1.0, None]
    assert ev.beendet([1.0, None, 3.0]) == [1.0, 3.0] and ev.mittel([1.0, 3.0]) == 2.0 and ev.mittel_beendet([None, None]) is None


def test_mittel_und_standardfehler():
    assert ev.standardfehler([1.0, 3.0]) == pytest.approx(1.0)                  # s = √2, durch √2
    assert ev.standardfehler([5.0, 5.0, 5.0]) == 0.0


def test_differenz_gepaart():
    v = ev.differenz([11.0, 13.0], [10.0, 10.0])
    assert (v.mittel, v.n) == (2.0, 2) and v.prozent == pytest.approx(20.0) and v.se == pytest.approx(math.sqrt(2) / math.sqrt(2) * 1.0)
    assert not ev.differenz([10.1, 10.1, 10.1], [10.0, 10.0, 10.0]).deutlich()          # 1 % < 2 %
    assert ev.differenz([10.5, 10.4, 10.6], [10.0, 10.0, 10.0]).deutlich()
    assert not ev.differenz([12.0, 8.0, 12.0, 8.0], [10.0] * 4).deutlich()               # Mittel 0 bei großer Streuung


def test_formate():
    assert ev.vorzeichen(5.25) == "+5,2" and ev.vorzeichen(-0.31) == "−0,3" and ev.vorzeichen(0.04) == "±0,0" and ev.vorzeichen(-0.04) == "±0,0"
    assert ev.komma(12.345) == "12,3" and ev.komma(0.987, 0) == "1"
    assert ev.tausend(3303.4) == "3 303" and ev.tausend(11700) == "11 700" and ev.tausend(999) == "999" and ev.tausend(-1234.56, 1) == "−1 234,6" and ev.tausend(1234567) == "1 234 567"


def test_last_null_ist_der_kern_in_der_auswertung():
    """Ohne Landlast: derselbe Lauf wie im Kern, Satz für Satz, mit jeder Regel."""
    a = an.Anlage(variante=an.RAHMEN, betrieb="laden", n_fahrzeuge=6, n_container=150)
    kern = ts_sim.laufe(a, 7, protokoll=True)
    for regel in C.REGELN:
        neu = ev.einzellauf(a, ev.land(0), regel, 7)
        assert neu.saetze == kern.saetze and not neu.verklemmt
        assert neu.werte["n_lkw"] == 0 and neu.werte["kran"] is None


def test_einzellauf_felder():
    a = ev.anlage("laden", an.RAHMEN, 6)
    lauf = ev.einzellauf(a, ev.land(4), "A", 8000, pruefen=True)
    assert set(lauf.werte) == set(ev.ALLE_FELDER) and lauf.funde == 0 and lauf.werte["status"] == ev.STATUS_OK
    assert 0 < lauf.werte["ganz"] <= lauf.werte["g"] and lauf.werte["n_lkw"] > 300
    assert lauf.werte["kran"] > 0 and lauf.werte["verweil"] > lauf.werte["kran"] and lauf.werte["kran95"] >= lauf.werte["kran"]
    assert ev.umschlag_ganz(lauf.fertigzeiten, a.n_container) == pytest.approx(lauf.werte["ganz"])
