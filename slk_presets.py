"""Permalink (begrenzen), Presets (Schnellstart in der Seitenleiste) und Zufalls-Seed-Knopf."""

import random
from collections.abc import Callable
from dataclasses import dataclass

import streamlit as st

import slk_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: Callable
    default: object
    lo: int | None = None
    hi: int | None = None
    optionen: tuple | None = None
    zu_url: Callable | None = None          # Wert → Text der Adresszeile (Standard: str)


def _ganz(text) -> int:
    return int(text)


def _regel(text):
    return C.URL_REGEL.get(str(text))


SETTING_SPECS = {
    "betrieb": SettingSpec("b", str, "laden", optionen=C.BETRIEBE),
    "bauart": SettingSpec("bauart", str, "RAHMEN", optionen=C.BAUARTEN),
    "fahrzeuge": SettingSpec("fz", _ganz, 6, optionen=C.FLOTTEN),
    "last": SettingSpec("last", _ganz, C.LASTSTERN["laden"], optionen=C.LASTEN),
    "regel_a": SettingSpec("ra", _regel, "L", optionen=C.REGELN, zu_url=C.REGEL_URL.get),
    "regel_b": SettingSpec("rb", _regel, "S", optionen=C.REGELN, zu_url=C.REGEL_URL.get),
    "plaetze": SettingSpec("pl", _ganz, C.PLAETZE, optionen=C.LANDPLAETZE),
    "zone": SettingSpec("zone", _ganz, 41, optionen=C.ZONEN),
    "art": SettingSpec("art", str, "gemischt", optionen=C.ARTEN),
    "seed": SettingSpec("seed", _ganz, C.DEFAULT_SEED, 0, C.SEED_MAX),
}


def bounds(key):
    spec = SETTING_SPECS[key]
    return spec.lo, spec.hi


def begrenzt(key, wert):
    """Wert auf den zulässigen Bereich bringen; None, wenn er nicht zu retten ist."""
    spec = SETTING_SPECS[key]
    if spec.optionen is not None:
        return wert if wert in spec.optionen else None
    if spec.lo is not None:
        wert = min(spec.hi, max(spec.lo, wert))
    return wert


def init_session_state_defaults():
    for key, spec in SETTING_SPECS.items():
        if key not in st.session_state:
            st.session_state[key] = spec.default


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen begrenzt."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for key, spec in SETTING_SPECS.items():
        if spec.url_param not in qp:
            continue
        try:
            wert = begrenzt(key, spec.caster(qp[spec.url_param]))
        except (ValueError, TypeError, OverflowError):
            continue
        if wert is not None:
            st.session_state[key] = wert
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {Schlüssel: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for key, value in values.items():
            spec = SETTING_SPECS[key]
            st.query_params[spec.url_param] = (spec.zu_url or str)(value)
    except Exception:
        pass


def preset_werte(name) -> dict:
    """Alle Regler eines Presets; was es nicht nennt, steht auf Standard (der Zufalls-Seed eingeschlossen)."""
    return {key: C.PRESETS[name].get(key, spec.default) for key, spec in SETTING_SPECS.items()}


def apply_preset(name):
    for key, wert in preset_werte(name).items():
        st.session_state[key] = wert


def betrieb_gewechselt():
    """Mit dem Betrieb springt die Last auf Last* des neuen Betriebs (Laden 4, Löschen 2); danach ist sie wieder frei wählbar."""
    st.session_state["last"] = C.LASTSTERN[st.session_state["betrieb"]]


def aktives_preset():
    """Name des Presets, dessen Werte genau den aktuellen Einstellungen entsprechen, sonst None."""
    for name in C.PRESETS:
        if all(st.session_state.get(key, SETTING_SPECS[key].default) == wert for key, wert in preset_werte(name).items()):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
                  type="primary" if aktiv == name else "secondary")


def randomize_seed():
    st.session_state["seed"] = random.randint(0, C.SEED_MAX)
