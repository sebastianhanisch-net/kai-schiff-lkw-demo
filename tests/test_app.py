"""Die ganze Seite mit Streamlits AppTest: jeder Preset-Knopf, jede Auswahl, gleiche Wahl in A und B, Last 0, Adresszeile."""

import os

from streamlit.testing.v1 import AppTest

import slk_constants as C

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _ohne_fehler(at):
    assert not at.exception, [str(e) for e in at.exception]


def _zahl(at, name):
    return len([m for m in at.metric if m.label == name])


def test_start_zeigt_zwei_laeufe_und_alle_abschnitte():
    at = _fresh_app()
    assert _zahl(at, "Umschlag je Brückenstunde") == 2
    ueberschriften = [s.value for s in at.subheader]
    assert len([x for x in ueberschriften if x.startswith("🔬")]) == 6
    assert any(x.startswith("🚧") for x in ueberschriften)
    assert len(at.get("plotly_chart")) == 4


def test_jeder_knopf():
    for index, label in enumerate([b.label for b in _fresh_app().button]):
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_jede_auswahl_der_seitenleiste():
    at = _fresh_app()
    for betrieb in C.BETRIEBE:
        at.sidebar.radio(key="betrieb").set_value(betrieb).run(timeout=TIMEOUT)
        _ohne_fehler(at)
    for bauart in C.BAUARTEN:
        at.sidebar.radio(key="bauart").set_value(bauart).run(timeout=TIMEOUT)
        _ohne_fehler(at)
    for fz in C.FLOTTEN:
        at.sidebar.select_slider(key="fahrzeuge").set_value(fz).run(timeout=TIMEOUT)
        _ohne_fehler(at)
    for last in C.LASTEN:
        at.sidebar.select_slider(key="last").set_value(last).run(timeout=TIMEOUT)
        _ohne_fehler(at)
    for plaetze in C.LANDPLAETZE:
        at.sidebar.select_slider(key="plaetze").set_value(plaetze).run(timeout=TIMEOUT)
        _ohne_fehler(at)
    for zone in C.ZONEN:
        at.sidebar.radio(key="zone").set_value(zone).run(timeout=TIMEOUT)
        _ohne_fehler(at)
    for art in C.ARTEN:
        at.sidebar.radio(key="art").set_value(art).run(timeout=TIMEOUT)
        _ohne_fehler(at)
    for regel in C.REGELN:
        at.sidebar.radio(key="regel_a").set_value(regel).run(timeout=TIMEOUT)
        _ohne_fehler(at)
        at.sidebar.radio(key="regel_b").set_value(regel).run(timeout=TIMEOUT)
        _ohne_fehler(at)


def test_gleiche_regel_zeigt_ein_ergebnis_und_keinen_vergleich():
    at = _fresh_app()
    at.sidebar.radio(key="regel_b").set_value("L").run(timeout=TIMEOUT)             # A ist „Land vor Schiff“
    _ohne_fehler(at)
    assert _zahl(at, "Umschlag je Brückenstunde") == 1
    assert not [r for r in at.radio if r.key == "draufsicht_lauf"]


def test_ohne_landlast_ist_die_regel_ohne_wirkung():
    at = _fresh_app()
    at.sidebar.select_slider(key="last").set_value(0).run(timeout=TIMEOUT)
    _ohne_fehler(at)
    assert _zahl(at, "Umschlag je Brückenstunde") == 1                              # A und B sind beide „ohne Landlast“
    assert [m.value for m in at.metric if m.label == "Lkw-Wartezeit am Kran"] == ["–"]


def test_betrieb_setzt_die_last_auf_last_stern():
    at = _fresh_app()
    assert at.sidebar.select_slider(key="last").value == C.LASTSTERN["laden"]
    at.sidebar.radio(key="betrieb").set_value("loeschen").run(timeout=TIMEOUT)
    _ohne_fehler(at)
    assert at.sidebar.select_slider(key="last").value == C.LASTSTERN["loeschen"]
    at.sidebar.select_slider(key="last").set_value(8).run(timeout=TIMEOUT)
    assert at.sidebar.select_slider(key="last").value == 8                           # danach bleibt sie frei wählbar


def test_nicht_vorgerechnete_einstellung_sagt_es():
    at = _fresh_app()
    at.sidebar.select_slider(key="plaetze").set_value(1).run(timeout=TIMEOUT)
    at.sidebar.radio(key="art").set_value("anlieferung").run(timeout=TIMEOUT)         # zwei Abweichungen vom Standard: keine Mittel
    _ohne_fehler(at)
    assert any("keine Mittel vorgerechnet" in i.value for i in at.info)
    assert all(c.value == "Mittel: nicht vorgerechnet" or "Mittel" not in c.value for c in at.caption if "Mittel: " in c.value)


def test_draufsicht_umschalten():
    at = _fresh_app()
    at.radio(key="draufsicht_lauf").set_value(at.radio(key="draufsicht_lauf").options[0]).run(timeout=TIMEOUT)
    _ohne_fehler(at)


def test_adresszeile_setzt_die_regler_und_wird_begrenzt():
    at = AppTest.from_file(APP_PATH)
    for k, v in {"b": "loeschen", "bauart": "STRADDLE", "fz": "5", "last": "8", "ra": "GL", "rb": "A", "pl": "2", "zone": "0", "art": "abholung", "seed": "7"}.items():
        at.query_params[k] = v
    at.run(timeout=TIMEOUT)
    _ohne_fehler(at)
    assert at.sidebar.radio(key="betrieb").value == "loeschen"
    assert at.sidebar.radio(key="bauart").value == "STRADDLE"
    assert at.sidebar.select_slider(key="fahrzeuge").value == 6          # 5 ist keine Auswahl: Standard
    assert at.sidebar.select_slider(key="last").value == 8
    assert at.sidebar.radio(key="regel_a").value == "G2"
    assert at.sidebar.radio(key="regel_b").value == "A"
    assert at.sidebar.select_slider(key="plaetze").value == 2
    assert at.sidebar.radio(key="zone").value == 0
    assert at.sidebar.radio(key="art").value == "abholung"
    assert at.sidebar.number_input(key="seed").value == 7
