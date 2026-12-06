"""Kontrolle gegen die Rohdaten der Bestätigungsmessung (derselbe Baustein, dieselben Zufalls-Seeds 8000 bis 8049, vor dem Bau der Demo gerechnet).

Die Demo hat die 11 700 Läufe ein zweites Mal gerechnet (`generate_precomputed.py`). Hier werden die Rohdaten Lauf für Lauf mit den vorgerechneten Werten verglichen und
die Urteile F1, F3, F4 und F11 aus den Rohdaten neu berechnet (eigener Code, ohne `slk_urteile`); jeder Unterschied über 1e-9 ist ein Fehler im Bau.
Die Rohdaten liegen außerhalb dieses Ordners (`terminalsimulation-planung/stueck5/ergebnisse/`); fehlen sie, wird übersprungen."""

import json
import math
from pathlib import Path

import pytest

import slk_constants as C
import slk_evaluation as ev
import slk_urteile as u

ROH = Path(__file__).resolve().parents[2] / "terminalsimulation-planung" / "stueck5" / "ergebnisse" / "roh_bestaetigung.json"
pytestmark = pytest.mark.skipif(not ROH.exists(), reason="roh_bestaetigung.json liegt nicht neben dem Demo-Ordner")
TOL = 1e-9


@pytest.fixture(scope="module")
def roh():
    return json.loads(ROH.read_text(encoding="utf-8"))


def _schluessel(fall):
    betrieb, bauart, fz, last, regel, seed, emp = fall
    return ev.schluessel(betrieb, bauart, fz, int(last), regel, emp), seed


def test_jeder_lauf_gleich(roh, vorgerechnet):
    """Umschlag, Dauer, Lkw-Wartezeit (ungerundet gespeichert) auf 1e-9; die gerundeten Felder auf ihre Rundung; Status und Funde."""
    zahl = 0
    for x in roh:
        key, seed = _schluessel(x["fall"])
        z = vorgerechnet["zellen"][key]
        i = vorgerechnet["seeds"].index(seed)
        assert not x["verklemmt"] and z["status"][i] == ev.STATUS_OK and z["funde"][i] == x["funde"] == 0
        assert abs(z["ganz"][i] - x["ganz"]) <= TOL, (key, seed)
        assert abs(z["dauer_h"][i] - x["dauer_h"]) <= TOL, (key, seed)
        assert abs(z["g"][i] - x["g_ganz"]) <= 1e-6, (key, seed)
        assert abs(z["see"][i] - x["see_warten_s"]) <= 6e-4, (key, seed)      # auf 3 Stellen gerundet gespeichert
        assert z["n_lkw"][i] == x["n_lkw"], (key, seed)
        if x["n_lkw"]:
            assert abs(z["kran"][i] - x["lkw_kran_s"]) <= TOL, (key, seed)
        zahl += 1
    assert zahl == 11_700


def _mittel(xs):
    return sum(xs) / len(xs)


def _reihe(roh, betrieb, bauart, fz, last, regel, feld, emp=""):
    return [x[feld] for x in sorted((x for x in roh if x["fall"][:5] == [betrieb, bauart, fz, float(last), regel] and x["fall"][6] == emp), key=lambda x: x["fall"][5])]


def test_f1_f3_f4_f11_aus_den_rohdaten(roh, vorgerechnet):
    einst = [(b, bt, fz) for b in ("laden", "loeschen") for bt in ("RAHMEN", "ATT", "STRADDLE") for fz in (3, 6)]
    stern = {"laden": 4, "loeschen": 2}
    # F1: Differenz Ä bei Last 0 minus Ä bei Last*, in Prozent von U0, deutlich (≥ 2 % und ≥ 2 Standardfehler)
    f1 = u.f1(vorgerechnet)
    for e, x in zip(einst, f1, strict=True):
        a, b = _reihe(roh, *e, 0, "A", "ganz"), _reihe(roh, *e, stern[e[0]], "A", "ganz")
        d = [p - q for p, q in zip(a, b, strict=True)]
        md = _mittel(d)
        se = math.sqrt(sum((v - md) ** 2 for v in d) / (len(d) - 1)) / math.sqrt(len(d))
        assert abs(x["diff"] - md) <= TOL and abs(x["se"] - se) <= TOL and abs(x["prozent"] - 100 * md / _mittel(a)) <= 1e-7
        assert x["deutlich"] == (md >= 0.02 * _mittel(a) and md >= 2 * se)
    assert sum(x["deutlich"] for x in f1) == 12
    # F3: Mittel über die Einstellungen von (U(S) − U(L)) in Pp des Umschlags ohne Landlast
    pp = [100 * (_mittel(_reihe(roh, *e, stern[e[0]], "S", "ganz")) - _mittel(_reihe(roh, *e, stern[e[0]], "L", "ganz"))) / _mittel(_reihe(roh, *e, 0, "A", "ganz")) for e in einst]
    f3 = u.f3(vorgerechnet)
    assert all(abs(p - q) <= 1e-7 for p, q in zip(pp, f3["pp"], strict=True)) and abs(_mittel(pp) - f3["mittel"]) <= 1e-7
    assert f3["s_ge_l"] == sum(_mittel(_reihe(roh, *e, stern[e[0]], "S", "ganz")) >= _mittel(_reihe(roh, *e, stern[e[0]], "L", "ganz")) for e in einst) == 12
    # F4: Lkw-Wartezeit bei L höchstens halb so lang wie bei S
    s = [_mittel(_reihe(roh, *e, stern[e[0]], "S", "lkw_kran_s")) for e in einst]
    l = [_mittel(_reihe(roh, *e, stern[e[0]], "L", "lkw_kran_s")) for e in einst]
    f4 = u.f4(vorgerechnet)
    assert all(abs(p - q) <= TOL for p, q in zip(s, f4["s"], strict=True)) and all(abs(p - q) <= TOL for p, q in zip(l, f4["l"], strict=True))
    assert f4["halb"] == sum(b <= 0.5 * a for a, b in zip(s, l, strict=True)) == 12
    # F11: kein Lauf verklemmt, keiner mit Fund, keiner über 100 h
    f11 = u.f11(vorgerechnet)
    assert f11["laeufe"] == len(roh) == 11_700 and f11["verklemmt"] == sum(x["verklemmt"] for x in roh) == 0
    assert f11["funde"] == sum(x["funde"] for x in roh) == 0 and f11["ueber"] == sum(x["dauer_h"] >= C.LAUFLAENGE_H for x in roh) == 0
    assert abs(f11["laengster"] - max(x["dauer_h"] for x in roh)) <= TOL
    erf = u.erfuellt(vorgerechnet)
    assert erf["F1"] and erf["F3"] and erf["F4"] and erf["F11"]
