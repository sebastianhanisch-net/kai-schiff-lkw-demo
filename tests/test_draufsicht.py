"""Jede Bauart, jeder Betrieb, jede Regel: Der unabhängige Protokollprüfer (mit den Landsätzen) findet nichts, und die Draufsicht baut aus dem Protokoll eine Seite
mit Lkw, deren Skript sich abspielen lässt. Die Draufsicht ist die Kernvorlage, zur Laufzeit um die Landseite ergänzt (`slk_szene_land`); der Kern bleibt unverändert."""

import shutil
import subprocess
from pathlib import Path

import pytest
import streamlit

import slk_constants as C
import slk_evaluation as ev
import slk_szene_land as sl
import tk_anlage as an
import tk_szene

NODE = shutil.which("node")
NACHRICHT = "streamlit:iframe:setSize"


@pytest.mark.parametrize("regel", C.REGELN)
@pytest.mark.parametrize("betrieb", C.BETRIEBE)
@pytest.mark.parametrize("bauart", C.BAUARTEN)
def test_protokoll_ohne_befund(bauart, betrieb, regel):
    a = an.Anlage(variante=bauart, betrieb=betrieb, n_fahrzeuge=9, n_container=150)
    lauf = ev.einzellauf(a, ev.land(8), regel, 31, pruefen=True)
    assert not lauf.verklemmt and lauf.funde == 0


def test_draufsicht_sendet_die_nachricht_die_streamlit_versteht():
    assert NACHRICHT in tk_szene.VORLAGE.read_text(encoding="utf-8")
    assert NACHRICHT in sl.seite([("x", sl.szene(*_kleiner_lauf()))], False)
    dateien = list((Path(streamlit.__file__).parent / "static" / "static" / "js").glob("IFrame*.js"))
    assert dateien and any(NACHRICHT in d.read_text(encoding="utf-8") for d in dateien)


def _kleiner_lauf(betrieb="laden", bay=41, last=6):
    a = an.Anlage(variante=an.RAHMEN, betrieb=betrieb, n_fahrzeuge=9, n_container=220)
    lauf = ev.einzellauf(a, ev.land(last, bay=bay), "L", 23)
    return lauf.kopf, lauf.saetze, 3_600_000, 600


def test_szene_hat_lkw_und_landplaetze():
    sz = sl.szene(*_kleiner_lauf())
    assert sz["land"] == {"bay": 41, "plaetze": 4} and len(sz["plaetze_l"]) == 6 and any(any(b) for b in sz["plaetze_l"]) and len(sz["schlange"]) == 6
    assert sz["dauer"] == 600


def test_seite_ohne_landlast_ist_der_kern():
    """Bei Last 0 gibt es keine Lkw: dieselbe Seite wie die Kern-Draufsicht (die Landergänzung bleibt weg)."""
    a = an.Anlage(variante=an.RAHMEN, betrieb="laden", n_fahrzeuge=9, n_container=220)
    lauf = ev.einzellauf(a, ev.land(0), "A", 23)
    sz = sl.szene(lauf.kopf, lauf.saetze, 3_600_000, 600)
    assert "land" not in sz


@pytest.mark.skipif(NODE is None, reason="Node ist nicht installiert")
@pytest.mark.parametrize("betrieb,bay,last", [("laden", 41, 6), ("loeschen", 0, 6), ("laden", 0, 6), ("laden", 41, 0)])
def test_skript_der_draufsicht(tmp_path, betrieb, bay, last):
    seite = tmp_path / "seite.html"
    seite.write_text(sl.seite([("Test", sl.szene(*_kleiner_lauf(betrieb, bay, last)))], False), encoding="utf-8")
    lauf = subprocess.run([NODE, str(Path(__file__).with_name("draufsicht_pruefen.js")), str(seite)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
