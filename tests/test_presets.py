"""Presets und Permalink: jeder Preset-Wert liegt im Reglerbereich, jedes Preset hat einen Hilfetext, Unsinn aus der Adresszeile wird begrenzt."""

import slk_constants as C
import slk_evaluation as ev
import slk_presets as pr


def test_jedes_preset_ist_zulaessig_und_erklaert():
    assert list(C.PRESETS) == list(C.PRESET_HELP)
    for name in C.PRESETS:
        for key, wert in pr.preset_werte(name).items():
            assert pr.begrenzt(key, wert) == wert, (name, key)
        assert set(C.PRESETS[name]) <= set(pr.SETTING_SPECS), name
        assert C.PRESET_HELP[name], name


def test_das_erste_preset_ist_der_standard():
    erstes = next(iter(C.PRESETS))
    assert pr.preset_werte(erstes) == {k: s.default for k, s in pr.SETTING_SPECS.items()}


def test_presets_sind_verschieden():
    werte = [tuple(sorted(pr.preset_werte(n).items())) for n in C.PRESETS]
    assert len(set(werte)) == len(werte)


def test_begrenzen():
    assert pr.begrenzt("fahrzeuge", 5) is None
    assert pr.begrenzt("last", 3) is None
    assert pr.begrenzt("plaetze", 3) is None
    assert pr.begrenzt("regel_a", "XY") is None
    assert pr.begrenzt("bauart", "XY") is None
    assert pr.begrenzt("betrieb", "umstapeln") is None
    assert pr.begrenzt("seed", -3) == 0
    assert pr.begrenzt("seed", 10**9) == C.SEED_MAX
    assert pr.begrenzt("last", 8) == 8


def test_regeln_in_der_adresszeile():
    """Ein Kürzel ohne Sonderzeichen je Regel, umkehrbar."""
    assert set(C.REGEL_URL) == set(C.REGELN) and len(set(C.REGEL_URL.values())) == len(C.REGELN)
    assert all(pr._regel(C.REGEL_URL[r]) == r for r in C.REGELN)
    assert pr._regel("G½") is None


def test_jedes_preset_liegt_im_vorgerechneten_raster(vorgerechnet):
    """Sonst zeigte die Seite für das Beispiel keine Mittel: beide Regeln (A und B) haben eine vorgerechnete Einstellung."""
    for name in C.PRESETS:
        w = pr.preset_werte(name)
        emp = ev.emp_von(w["plaetze"], w["zone"], C.ART_ABHOLUNG[w["art"]])
        assert emp is not None, name
        for regel in (w["regel_a"], w["regel_b"]):
            assert ev.vorhanden(vorgerechnet, w["betrieb"], w["bauart"], w["fahrzeuge"], w["last"], regel, emp), (name, regel)
