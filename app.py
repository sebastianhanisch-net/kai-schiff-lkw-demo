"""Schiff oder Lkw: Wem gehört der Stapelkran? - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Ereignisdiskretes Modell der Seeseite eines Containerterminals (Brücken, Fahrzeuge, Stapelkräne) mit Lkw an der Landseite der Stapelblöcke. Schiff und Lkw teilen sich nur den
Stapelkran; die Demo fragt, was die Landlast den Umschlag kostet und wer zahlt, wenn eine Regel einem von beiden Vorrang gibt. Alle Anlagenwerte sind Annahmen; das Modell ist
nicht validiert. Kern: tk_*.py und ts_*.py (Kopie aus der gemeinsamen Quelle der Reihe), Seite und Auswertung: slk_*.py.

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)

import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden

import slk_constants as C
import slk_evaluation as ev
import slk_szene_land
import slk_urteile as u
import slk_visualization as vis
from slk_layout import dunkles_design, kopf_css
from slk_pdf_export import bericht
from slk_presets import (
    betrieb_gewechselt,
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

komma = ev.komma
STUECK_1 = "https://sebastianhanisch-kai-entkopplung-demo.streamlit.app"
STUECK_2 = "https://sebastianhanisch-kai-zuteilung-demo.streamlit.app"
STUECK_3 = "https://sebastianhanisch-kai-vorab-demo.streamlit.app"
STUECK_4 = "https://sebastianhanisch-kai-ladefolge-demo.streamlit.app"

st.set_page_config(page_title="Schiff oder Lkw am Stapelkran – Sebastian Hanisch", layout="wide")


@st.cache_resource(show_spinner=False)
def _vorgerechnet():
    return ev.lade_precomputed()


@st.cache_data(show_spinner=False, max_entries=32)
def _lauf(betrieb, bauart, fahrzeuge, last, regel, plaetze, zone, art, seed):
    """Ein Lauf, auf das eingedampft, was die Seite braucht (das Protokoll selbst wäre zu groß für den Zwischenspeicher)."""
    r = ev.einzellauf(ev.anlage(betrieb, bauart, fahrzeuge), ev.land(last, plaetze, zone, C.ART_ABHOLUNG[art]), regel, seed)
    try:
        r.szene = slk_szene_land.szene(r.kopf, r.saetze, von=C.SZENE_AB_H * 3_600_000, dauer_s=C.SZENE_DAUER_S)
    except Exception:                                   # eine Draufsicht ist nur ein Zusatz
        r.szene = None
    r.kopf, r.saetze = None, None
    return r


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in slk_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🚢 Schiff oder Lkw: Wem gehört der Stapelkran?")
st.markdown(
    """
Am Stapelkran eines Blocks treffen zwei Aufträge zusammen: **Schiffsaufträge** (beim Laden: Container aus dem Stapel zum Übergabeplatz für die Fahrzeuge zur Brücke; beim Löschen: von
dort in den Stapel) und **Lkw-Aufträge** (ein Lkw holt einen Container ab oder liefert einen an). Beide brauchen denselben Kran, und der Kran unterbricht nichts. Diese Demo fragt: **Was
kostet die Landlast den Umschlag am Schiff, und wer zahlt, wenn eine Regel entscheidet, wem der Kran als Nächstes gehört?** Alle Anlagenwerte sind **angenommen**; das Modell ist
**nicht validiert**. Fünftes Stück der Reihe zum Containerterminal, nach [Wie viele Fahrzeuge braucht eine Brücke?](%s), [Zählen oder rechnen](%s), [Vorab auslagern](%s) und
[Freiheit in der Ladefolge](%s)
""" % (STUECK_1, STUECK_2, STUECK_3, STUECK_4)
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/schiff-oder-lkw-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Am Stapelkran eines Lagerblocks treffen zwei Arten von Aufträgen zusammen: Schiffsaufträge, bei denen Container aus dem Stapel zur Brücke gebracht oder von dort in den Stapel gestellt werden, und Aufträge von Lkw, die einen Container abholen oder anliefern. Beide brauchen denselben Kran, und der Kran bricht nichts ab, was er begonnen hat. Wird er frei und warten beide, entscheidet eine Vorrangregel, wer als Nächstes dran ist. Wer bevorzugt wird, gewinnt, und der andere zahlt. Die Demo misst, wie viel Tempo am Schiff (Umschlag: Container je Stunde und Brücke) der Lkw-Verkehr kostet, wer bei welcher Regel zahlt und ob eine Mischregel ein guter Kompromiss ist. Alle Anlagenwerte sind ausgedacht.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/schiff-oder-lkw-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert die Anlage", expanded=True):
    st.markdown(
        """
Die Seeseite ist die der ersten Stücke: Drei Brücken **laden** oder **löschen** je 500 Container, ein gemeinsamer Pool von Fahrzeugen fährt zwischen Brücken und den sechs
Blöcken des Lagers, jeder Block hat einen **Stapelkran** und vier Übergabeplätze. Neu ist die **Landseite**: Je Block kommen **Lkw** nach einem Zufallsstrom (gleichmäßig über die
Zeit, mit zufälligem Abstand; Mittelwert: die Last in Lkw je Stunde und Block). Jeder Lkw stellt sich an einen der **Landplätze** des Blocks; ist einer frei, entsteht sein Auftrag.
Bei einer **Abholung** holt der Kran den Container des Lkw aus dem Stapel und stellt ihn an der **Landzone** ab, der Lkw positioniert sich dort (30 s), nimmt ihn auf und fährt ab. Bei
einer **Anlieferung** nimmt der Kran den Container vom Lkw in der Landzone, der Lkw fährt ab, und der Kran stapelt den Container ein. Es wird **nicht umgestapelt**, der Container eines Lkw
liegt an einer zufälligen Stelle des Blocks, gleich wahrscheinlich.

**Wem gehört der Kran?** Wird der Kran eines Blocks frei und warten dort ein Schiffs- und ein Lkw-Auftrag, entscheidet die **Vorrangregel**: **Schiff vor Land**, **Land vor Schiff**,
**Älteste zuerst** (wer zuerst bereit war) oder eine der beiden **Mischungen**: Bei „schiffsnah“ bekommt der Lkw den Kran erst, wenn er mehr als doppelt so lange gewartet hat wie der
Schiffsauftrag, sonst das Schiff; bei „landnah“ bekommt das Schiff den Kran erst, wenn es mindestens doppelt so lange gewartet hat wie der Lkw, sonst der Lkw. Ein laufender Auftrag wird nie
unterbrochen.

**Gemessen** wird der **Umschlag je Brückenstunde**: 500 Container geteilt durch die Stunden, bis die **letzte** Brücke fertig ist, daneben die **Brückengrenze**: derselbe Wert, wenn
keine Brücke je auf ein Fahrzeug wartet (eine Obergrenze). Die Last ist in Lkw je Stunde und Block angegeben; **Last\\*** ist die Last, mit der die Messung hauptsächlich rechnet: beim Laden 4,
beim Löschen 2. Der Zufalls-Seed legt die Ankünfte der Lkw und die Dauern der Brücken fest und ist für alle Regeln derselbe.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Anlage")
    betrieb = st.radio("Betrieb", C.BETRIEBE, key="betrieb", format_func=C.BETRIEB_NAME.get, on_change=betrieb_gewechselt,
                       help="Laden oder Löschen des Schiffs. Mit dem Betrieb springt die Last auf Last* (Laden 4, Löschen 2), danach ist sie frei wählbar.")
    bauart = st.radio("Bauart", C.BAUARTEN, key="bauart", format_func=C.BAUART_NAME.get)
    fahrzeuge = st.select_slider("Fahrzeuge je Brücke", C.FLOTTEN, key="fahrzeuge", help="Der Pool aller Fahrzeuge ist dreimal so groß. Nur die gemessenen Werte.")
    st.header("🚛 Landseite")
    last = st.select_slider("Lkw je Stunde und Block", C.LASTEN, key="last", help="0 schaltet die Landseite aus: Der Lauf ist dann der des Kerns der Reihe (ohne Lkw). Last*: Laden 4, Löschen 2.")
    plaetze = st.select_slider("Landplätze je Block", C.LANDPLAETZE, key="plaetze", help="Wie viele Lkw je Block gleichzeitig einen Auftrag haben dürfen (auch während der Bearbeitung); weitere stehen in der Schlange davor.")
    zone = st.radio("Landzone", C.ZONEN, key="zone", format_func=C.ZONE_NAME.get, help="Wo der Kran den Container für den Lkw abstellt oder übernimmt.")
    art = st.radio("Art der Lkw-Aufträge", C.ARTEN, key="art", format_func=C.ART_NAME.get)
    st.header("⚖️ Vorrang am Kran")
    regel_a = st.radio("Regel A", C.REGELN, key="regel_a", format_func=C.REGEL_NAME.get, help="Wer den Kran bekommt, wenn Schiff und Lkw gleichzeitig warten. Ohne Landlast ohne Wirkung.")
    regel_b = st.radio("Regel B (Vergleich)", C.REGELN, key="regel_b", format_func=C.REGEL_NAME.get,
                       help="Bekommt dieselben Lkw und dieselben Zeiten der Brücke. Gleiche Wahl wie A: nur ein Ergebnis.")
    st.caption("Brücken (3), Blöcke (6), Übergabeplätze (4), Container (500 je Brücke) und das Positionieren (30 s) sind fest.")
    st.markdown("**Zufalls-Seed dieses Laufs**")
    seed = st.number_input("Zufalls-Seed", *bounds("seed"), key="seed", step=1)
    st.button("🎲 Neue Lkw und Dauern erzeugen", width="stretch", on_click=randomize_seed)
    st.caption("Ändert nur den einen Lauf (Draufsicht und große Zahlen). Die Mittel und Experimente beruhen auf festen Zufalls-Seeds.")

sync_query_params({"betrieb": betrieb, "bauart": bauart, "fahrzeuge": int(fahrzeuge), "last": int(last), "regel_a": regel_a, "regel_b": regel_b,
                   "plaetze": int(plaetze), "zone": int(zone), "art": art, "seed": int(seed)})

daten = _vorgerechnet()
wahl_a, wahl_b = ev.normiert(int(last), regel_a), ev.normiert(int(last), regel_b)
zwei = wahl_a != wahl_b
gezeigt = [wahl_a, wahl_b] if zwei else [wahl_a]
emp = ev.emp_von(int(plaetze), int(zone), C.ART_ABHOLUNG[art])      # welche Änderung gegen den Standard (E1 …) zu den Landwerten gehört; None: mehrere
last_ref = int(last) if int(last) > 0 else C.LASTSTERN[betrieb]      # die Experimente 2 bis 4 brauchen Landlast
e_ref = (betrieb, bauart, int(fahrzeuge))


def text_von(wahl, kurz=False):
    last_, regel_ = wahl
    if last_ == 0:
        return "ohne Landlast"
    return C.REGEL_KURZ[regel_] if kurz else C.REGEL_NAME[regel_]


with st.spinner("Läufe werden gerechnet …"):
    laeufe = {w: _lauf(betrieb, bauart, int(fahrzeuge), w[0], w[1], int(plaetze), int(zone), art, int(seed)) for w in gezeigt}


def _vorgerechnete_werte(wahl, feld="ganz"):
    """Werte aller Zufalls-Seeds der aktuellen Einstellung, oder None, wenn sie nicht vorgerechnet ist (mehrere Landwerte vom Standard verschieden, nicht gemessene Regel)."""
    if emp is None:
        return None
    emp_ = emp if wahl[0] > 0 else ""
    if emp_ and ((bauart, int(fahrzeuge), wahl[0]) != (C.EMP_BAUART, C.EMP_FLOTTE, C.LASTSTERN[betrieb]) or wahl[1] not in C.EMP_REGELN):
        return None                                      # die Änderungen E1 bis E7 sind nur für Rahmen, 6 Fahrzeuge, Last* und die Regeln S, Ä, L gerechnet
    if not ev.vorhanden(daten, betrieb, bauart, int(fahrzeuge), wahl[0], wahl[1], emp_):
        return None
    return ev.werte(daten, betrieb, bauart, int(fahrzeuge), wahl[0], wahl[1], feld, emp_)


def _mittel_text(wahl, feld, einheit="", stellen=1):
    w = _vorgerechnete_werte(wahl, feld)
    if w is None:
        return "Mittel: nicht vorgerechnet"
    w = ev.beendet(w)
    return "Mittel: –" if not w else "Mittel: %s%s" % (ev.tausend(ev.mittel(w), stellen), einheit)


# --- Draufsicht ----------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🗺️ Draufsicht")
if zwei:
    if st.session_state.get("draufsicht_lauf") not in gezeigt:      # ein Wert aus einer früheren Einstellung (andere Last oder Regel) gilt nicht mehr
        st.session_state.pop("draufsicht_lauf", None)
    welche = st.radio("Gezeigt wird", gezeigt, horizontal=True, key="draufsicht_lauf", format_func=text_von)
else:
    welche = wahl_a
if laeufe[welche].szene:
    st.caption("%d Minuten, beginnend %d Stunden nach Beginn des Laufs; %sdieselben Lkw-Ankünfte und dieselben Zeiten der Brücke. Die Draufsicht rechnet nichts, sie spielt das Protokoll des "
               "Laufs ab. Die Zähler darin gelten nur für diesen Ausschnitt. Lkw stehen unter den Blöcken auf ihren Landplätzen, davor die Schlange; der Kran ist bei einem Lkw-Auftrag "
               "türkis gefärbt."
               % (C.SZENE_DAUER_S // 60, C.SZENE_AB_H, "für beide Läufe derselbe Zeitpunkt, " if zwei else ""))
    st.iframe(slk_szene_land.seite([("%s, %d Fahrzeuge je Brücke, %s" % (text_von(welche), fahrzeuge, C.BETRIEB_NAME[betrieb]), laeufe[welche].szene)], dunkles_design()), height="content")
else:
    st.warning("Keine Draufsicht für diesen Lauf.")

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
st.caption("Große Zahl: der eine Lauf mit dem eingestellten Zufalls-Seed. Darunter: Mittel über %d vorgerechnete Läufe mit festen Zufalls-Seeds (nur für die gemessenen Einstellungen)."
           % len(C.MESS_SEEDS))
if emp is None:
    st.info("Mehrere Landwerte weichen vom Standard ab; dafür sind keine Mittel vorgerechnet (nur der Standard und je eine Änderung, siehe „Wie sicher sind die Annahmen?“).")

a = laeufe[wahl_a]
b = laeufe[wahl_b] if zwei else None
spalten = st.columns(len(gezeigt))
for spalte, w in zip(spalten, gezeigt):
    lauf = laeufe[w]
    with spalte:
        st.markdown("**%s: %s**" % ("A" if w == wahl_a else "B", text_von(w)))
        if lauf.verklemmt:
            st.error("Verklemmt nach %s h." % komma(lauf.stand_ms / 3_600_000))
            continue
        v = lauf.werte
        ref = b if (zwei and w == wahl_a and not b.verklemmt) else None
        m1, m2 = st.columns(2)
        m3, m4 = st.columns(2)
        m1.metric("Umschlag je Brückenstunde", komma(v["ganz"]),
                  delta=("%s %% gegen B" % ev.vorzeichen(100 * (v["ganz"] / ref.werte["ganz"] - 1)).replace("−", "-")) if ref else None,    # mit ASCII-Minus: nur so färbt Streamlit rot
                  help="500 Container je Brücke geteilt durch die Stunden, bis die letzte Brücke fertig ist. Brückengrenze dieses Laufs: %s." % komma(v["g"]))
        m1.caption(_mittel_text(w, "ganz"))
        m2.metric("Lkw-Wartezeit am Kran", "–" if v["kran"] is None else "%s s" % ev.tausend(v["kran"], 0),
                  help="Vom Beginn des Auftrags (der Lkw hat einen Landplatz) bis der Stapelkran ihn beginnt; Mittel über alle Lkw.")
        m2.caption("Keine Lkw" if v["kran"] is None else _mittel_text(w, "kran", " s", 0))
        m3.metric("Lkw-Verweilzeit", "–" if v["verweil"] is None else "%s s" % ev.tausend(v["verweil"], 0),
                  help="Von der Ankunft (auch die Zeit in der Schlange vor den Landplätzen) bis zur Abfahrt; Mittel über alle Lkw.")
        m3.caption("Keine Lkw" if v["verweil"] is None else _mittel_text(w, "verweil", " s", 0))
        m4.metric("Wartezeit Schiffsauftrag", "%s s" % ev.tausend(v["see"], 0),
                  help="Vom Moment, in dem der Auftrag bereit ist, bis der Stapelkran ihn beginnt; Mittel über alle Schiffsaufträge.")
        m4.caption(_mittel_text(w, "see", " s", 0))
        if v["n_lkw"]:
            st.caption("%s Lkw in diesem Lauf; längste Schlange vor den Landplätzen eines Blocks: %d." % (ev.tausend(v["n_lkw"]), v["schlange"]))

art_einzel, text_einzel = u.verdict_einzel(text_von(wahl_a), a, text_von(wahl_b) if zwei else None, b)
getattr(st, art_einzel)(text_einzel)
text_paar = None
if zwei:
    ua, ub = _vorgerechnete_werte(wahl_a), _vorgerechnete_werte(wahl_b)
    if ua is None or ub is None:
        st.caption("Für diesen Vergleich sind keine Mittel vorgerechnet.")
    else:
        art_paar, text_paar = u.verdict_paar(text_von(wahl_a), text_von(wahl_b), ua, ub, _vorgerechnete_werte(wahl_a, "kran"), _vorgerechnete_werte(wahl_b, "kran"))
        getattr(st, art_paar)(text_paar)

kennzahlen = []
for w in gezeigt:
    lauf = laeufe[w]
    kennzahlen.append((text_von(w), "verklemmt nach %s h" % komma(lauf.stand_ms / 3_600_000) if lauf.verklemmt else
                       "%s Container je Brückenstunde%s" % (komma(lauf.werte["ganz"]), "" if lauf.werte["kran"] is None else
                                                            ", Wartezeit eines Lkw auf den Kran %s s" % ev.tausend(lauf.werte["kran"], 0))))
einstellungen = [("Betrieb", C.BETRIEB_NAME[betrieb]), ("Bauart", C.BAUART_NAME[bauart]), ("Fahrzeuge je Brücke", int(fahrzeuge)), ("Lkw je Stunde und Block", int(last)),
                 ("Landplätze je Block", int(plaetze)), ("Landzone", C.ZONE_NAME[int(zone)]), ("Art der Lkw-Aufträge", C.ART_NAME[art]), ("Zufalls-Seed", int(seed))]
st.download_button("📄 Bericht als PDF", data=bericht("Schiff oder Lkw am Stapelkran", einstellungen, kennzahlen, [t for t in (text_einzel, text_paar) if t]),
                   file_name="schiff_oder_lkw.pdf", mime="application/pdf", on_click="ignore")

st.markdown("---")


def _m(e, last_, regel, feld="ganz", emp_=""):
    return u.m(daten, e, last_, regel, feld, emp_)


def _tabelle(kopf, zeilen):
    return "\n".join(["| %s |" % " | ".join(kopf), "|%s|" % "|".join("---" for _ in kopf)] + ["| %s |" % " | ".join(z) for z in zeilen])


# --- Experiment 1 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Was kostet die Landlast?")
st.caption("Umschlag je Brückenstunde über der Last, je Regel eine Linie, für %s, %d Fahrzeuge je Brücke (Mittel über %d Zufalls-Seeds); die gestrichelte Linie ist die Brückengrenze. "
           "Bei Last 0 gibt es keine Lkw und die Regel keine Wirkung." % (C.BAUART_NAME[bauart], fahrzeuge, len(C.MESS_SEEDS)))
je1, grenzen = {}, {}
for bt in C.BETRIEBE:
    e = (bt, bauart, int(fahrzeuge))
    je1[bt] = {r: {0: _m(e, 0, "A"), **{la: _m(e, la, r) for la in C.LASTEN[1:]}} for r in C.REGELN}
    grenzen[bt] = _m(e, 0, "A", "g")
st.plotly_chart(vis.umschlag_ueber_last(je1, grenzen), width="stretch", key="kosten")
art, text = u.verdict_kosten(u.f1(daten))
getattr(st, art)(text)

st.markdown("---")

# --- Experiment 2 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Wer zahlt?")
st.caption("Jede Regel ein Punkt, für %s, %s, %d Fahrzeuge je Brücke, Last %d (Mittel über %d Zufalls-Seeds). Weiter links ist besser für das Schiff (weniger Umschlag verloren), tiefer "
           "besser für den Lkw (kürzere Wartezeit). Beim Löschen sind die hohen Wartezeiten bei „Schiff vor Land“ schon bei Last* ein Zeichen von Überlast (Rückstau vor den Landplätzen); sie sind zum Teil an die Lauflänge gebunden." % (C.BETRIEB_NAME[betrieb], C.BAUART_KURZ[bauart], fahrzeuge, last_ref, len(C.MESS_SEEDS)))
punkte = [(r, u.verlust(daten, e_ref, last_ref, r), _m(e_ref, last_ref, r, "kran")) for r in C.REGELN]
st.plotly_chart(vis.zahlt(punkte), width="stretch", key="zahlt")
art, text = u.verdict_zahlt(u.f3(daten), u.f4(daten))
getattr(st, art)(text)

st.markdown("---")

# --- Experiment 3 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Wer wartet auf wen?")
st.caption("Wartezeit eines Auftrags auf den Stapelkran, aufgeteilt nach dem, was der Kran in dieser Zeit tut (Mittel über die Aufträge und %d Zufalls-Seeds), für %s, %s, %d Fahrzeuge "
           "je Brücke, Last %d." % (len(C.MESS_SEEDS), C.BETRIEB_NAME[betrieb], C.BAUART_KURZ[bauart], fahrzeuge, last_ref))
je3 = {"lkw": {r: {z: _m(e_ref, last_ref, r, "ml_" + z) for z in ev.MATRIX_ZUSTAENDE} for r in ("S", "A", "L")},
       "see": {r: {z: _m(e_ref, last_ref, r, "ms_" + z) for z in ev.MATRIX_ZUSTAENDE} for r in ("S", "A", "L")}}
st.plotly_chart(vis.wer_wartet(je3), width="stretch", key="wartet")
art, text = u.verdict_wartet(u.f5(daten))
getattr(st, art)(text)

st.markdown("---")

# --- Experiment 4 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Überlast")
st.caption("Wartezeit der Lkw auf den Kran und Verlust an Umschlag (gegen Last 0) über der Last, je Regel eine Linie, für %s, %s, %d Fahrzeuge je Brücke. Bei Überlast (bei „Schiff vor Land“ beim Löschen schon bei Last*, beim Laden bei Last 8) sind die Lkw-Mittel zum Teil an "
           "die Lauflänge gebunden (es kommen Lkw, solange das Schiff arbeitet): Sie sind keine Werte eines Gleichgewichts." % (C.BETRIEB_NAME[betrieb], C.BAUART_KURZ[bauart], fahrzeuge))
je4 = {r: {la: (_m(e_ref, la, r, "kran"), u.verlust(daten, e_ref, la, r)) for la in C.LASTEN[1:]} for r in C.REGELN}
st.plotly_chart(vis.ueberlast(je4), width="stretch", key="ueberlast")
art, text = u.verdict_ueberlast(u.f8(daten))
getattr(st, art)(text)

st.markdown("---")

# --- Experiment 5 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Wie sicher sind die Annahmen?")
e_emp = (betrieb, C.EMP_BAUART, C.EMP_FLOTTE)
st.caption("Je eine Änderung gegen den Standard, für %s, %s, %d Fahrzeuge je Brücke, Last %d (Mittel über %d Zufalls-Seeds): Wartezeit der Lkw auf den Kran und Unterschied im Umschlag zwischen "
           "„%s“ und „%s“." % (C.BETRIEB_NAME[betrieb], C.BAUART_KURZ[C.EMP_BAUART], C.EMP_FLOTTE, C.LASTSTERN[betrieb], len(C.MESS_SEEDS), C.REGEL_NAME["S"], C.REGEL_NAME["L"]))
zeilen = []
for emp_name in ("",) + tuple(C.EMPFINDLICHKEIT):
    la = C.LASTSTERN[betrieb]
    kran = {r: _m(e_emp, la, r, "kran", emp_name) for r in C.EMP_REGELN}
    pp = u.abstand_pp(daten, e_emp, la, "S", "L", emp_name)
    zeilen.append(["%s%s" % (emp_name + ": " if emp_name else "", C.EMP_NAME[emp_name])] + [ev.tausend(kran[r], 0) + " s" for r in C.EMP_REGELN] + [ev.vorzeichen(pp) + " Pp"])
st.markdown(_tabelle(["Annahme"] + ["Lkw-Wartezeit bei %s" % C.REGEL_NAME[r] for r in C.EMP_REGELN] + ["Umschlag Schiff vor Land minus Land vor Schiff"], zeilen))
rang, n_aend = u.rangfolge_haelt(daten)
art, text = u.verdict_annahmen(u.f10(daten), rang, n_aend)
getattr(st, art)(text)

st.markdown("---")

# --- Experiment 6 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Alle Einstellungen")
st.caption("Bei Last* (Laden %d, Löschen %d Lkw je Stunde und Block), Mittel über %d Zufalls-Seeds. Fett: Die Landlast kostet bei „%s“ deutlich Umschlag (mindestens %d %% des Umschlags ohne "
           "Landlast und mindestens %d Standardfehler)." % (C.LASTSTERN["laden"], C.LASTSTERN["loeschen"], len(C.MESS_SEEDS), C.REGEL_NAME["A"], C.DEUTLICH_PROZENT, C.DEUTLICH_SE))
zeilen = []
for x in u.f1(daten):
    e = x["e"]
    la = u.lst(e)
    verlust_text = "%s %%" % komma(x["prozent"])
    zeilen.append(["%s, %s, %d Fahrzeuge" % (C.BETRIEB_NAME[e[0]], C.BAUART_KURZ[e[1]], e[2]), komma(_m(e, 0, "A")), "**%s**" % verlust_text if x["deutlich"] else verlust_text,
                   ev.vorzeichen(u.abstand_pp(daten, e, la, "S", "L")) + " Pp", ev.tausend(_m(e, la, "S", "kran"), 0) + " s", ev.tausend(_m(e, la, "L", "kran"), 0) + " s"])
st.markdown(_tabelle(["Einstellung", "Umschlag ohne Landlast", "Verlust bei Älteste zuerst", "Schiff vor Land minus Land vor Schiff (Umschlag)", "Lkw-Wartezeit bei Schiff vor Land",
                      "Lkw-Wartezeit bei Land vor Schiff"], zeilen))
art, text = u.verdict_alle(u.erfuellt(daten), len(u.EINST))
getattr(st, art)(text)

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Was das Modell annimmt oder weglässt | Was daraus folgt |
|---|---|
| **Keine Betriebsdaten:** Zeiten, Wege und Häufigkeiten sind angenommen | Die Zahlen zeigen, wie sich dieses Modell verhält, nicht was ein bestimmtes Terminal leistet. |
| **Die Lkw kommen ohne Muster:** gleichmäßig über die Zeit mit zufälligem Abstand, an einen gleich wahrscheinlichen Block, mit einem gleich wahrscheinlichen Container | Kein Beleg, kein Betriebsmuster. Ein Spitzenprofil der Ankünfte ist unter „Wie sicher sind die Annahmen?“ gerechnet. |
| **Kein Umstapeln:** Der Kran holt jeden Container, wo er liegt, ohne darüberliegende zu versetzen | Das begünstigt den Lkw; ein Lager mit Gedächtnis ist nicht modelliert. |
| **Landzone, 30 s Positionieren, Landplätze, Anteil der Abholungen** sind Annahmen ohne Beleg | Ihre Wirkung zeigt „Wie sicher sind die Annahmen?“ (je eine Änderung); mehrere zugleich sind nicht gerechnet. |
| **Nicht unterbrechend, ein Kran je Block** | Ein laufender Auftrag wird nie abgebrochen; zwei Kräne je Block, ein Fernbediener oder eine Reihenfolge nach Fristen sind nicht untersucht. |
| **Kein Tor, keine Termine, kein Vorab, keine Freiheit in der Ladefolge** | Ob Vorab oder Freiheit die Landlast auffangen, ist nicht gemessen. |
| **Überlast:** Bei „Schiff vor Land“ zeigt das Löschen schon bei Last* einen Rückstau vor den Landplätzen, das Laden bei Last 8, gedeutet als Überlast; dort sind die Lkw-Mittel zum Teil an die Lauflänge gebunden | Es sind keine Werte eines Gleichgewichts; Überlast ist hier eine Deutung des Rückstaus, keine eigene Messgröße. Bei „Älteste zuerst“ und „Land vor Schiff“ gibt es beim Löschen mit Last 4 keinen Rückstau vor den Landplätzen und bei Last 8 nur einen kleinen. |
| **Hohe Auslastung:** Last* ist so gewählt, dass der Kran stark, aber nicht dauernd belegt ist | Die Aussagen „bei Last*“ gelten für diese hohe Auslastung, nicht für ein ruhiges Terminal. |
| **Keine Verklemmung gefunden, bewiesen ist nichts** | In den vorgerechneten %s Läufen kam keine vor; eine gezielte Suche vor dem Bau mit anderen Zufalls-Seeds (liegt nicht in dieser Demo) fand auch keine. |
""".replace("%s", ev.tausend(u.f11(daten)["laeufe"]))
)

st.markdown("**Was vor der Messung erwartet war und sich nicht bestätigt hat**")
st.caption("Vor dem Bau waren elf Aussagen mit Schwellen festgelegt. Diese haben die Messung auf den Zufalls-Seeds der Demo nicht bestanden oder wurden nachträglich geändert; ihre Zahlen stehen hier, "
           "damit die Seite nicht nur die bestandenen Aussagen zeigt.")
st.markdown(_tabelle(["Erwartung", "Messung", "Aussage"], [[erw, bef, k] for k, erw, bef in u.verfehlt(daten)]))

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/schiff-oder-lkw-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind Brücken, die ihre Container bewegen, und Lkw, die denselben Stapelkran brauchen. Gesucht ist, wer den Kran bei welcher Regel als Nächstes bekommt und wie schnell die letzte Brücke dabei fertig wird.

| Symbol | Bedeutung |
|---|---|
| $U$ | Umschlag je Brückenstunde: 500 Container geteilt durch die Stunden, bis die letzte Brücke fertig ist |
| $b$, $T_b$ | eine Brücke bzw. der Zeitpunkt, zu dem Brücke $b$ ihren 500. Container fertig hat |
| $3600\,\text{s}$ | eine Stunde in Sekunden |
| $t$ | Zeitpunkt, zu dem der Kran frei wird und die Regel entscheidet |
| $s$, $l$ | Bereitzeit des wählbaren Schiffsauftrags bzw. Lkw-Auftrags (ab da wartet er auf den Kran) |
| $t - s$, $t - l$ | bisherige Wartezeit des Schiffsauftrags bzw. des Lkw-Auftrags |
| S, L, Ä, G½, G2 | die fünf Regeln: Schiff vor Land, Land vor Schiff, Älteste zuerst, schiffsnahe und landnahe Mischung |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/schiff-oder-lkw-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
Dies ist eine Skizze; sie nennt die wesentlichen Werte, nicht jede Ablaufregel. Zeit läuft ereignisgesteuert in ganzen Millisekunden. Die Seeseite (Anlage, Fahrzeiten, Brücke,
Block und Stapelkran) ist die des ersten Stücks mit dessen Standardwerten, mit Maß und Brückengrenze wie im vierten Stück.

**Maß:** Mit $T_b$ als Zeitpunkt, zu dem Brücke $b$ ihren 500. Container fertig hat, ist der Umschlag je Brückenstunde

$$U = \frac{500}{\max_b T_b / 3600\,\text{s}}$$

**Lkw:** Je Block kommen Lkw mit unabhängigen, exponentiell verteilten Abständen (Rate: die Last in Lkw je Stunde). Jeder Lkw bekommt nach der Ankunft einen freien Landplatz
und erzeugt dann seinen Kranauftrag mit der Bereitzeit $p$. Ankünfte nach dem Schiffsende entfallen, alle schon angekommenen Lkw werden noch bedient.

**Kranzeit:** Fahrt in Längs- und Querrichtung mit Höchsttempo und Beschleunigung, die langsamere Achse bestimmt die Dauer; Greifen als Absenken, Greifen (2 s) und Anheben, abhängig
von der Stapelhöhe $h = (\text{Lage} - 1) \cdot 2{,}6\,\text{m}$. Abholung: Fahrt zum Container, Greifen, Fahrt zur Landzone, danach Positionieren des Lkw (30 s) und Greifen. Anlieferung
in der umgekehrten Folge.

**Vorrang:** Wird ein Kran frei und sind ein Schiffsauftrag mit der Bereitzeit $s$ und ein Lkw-Auftrag mit der Bereitzeit $l$ wählbar, wählt die Regel zur Zeit $t$ (Gleichstand: Schiff)

$$\text{S: Schiff,}\qquad \text{L: Lkw,}\qquad \text{Ä: der mit dem kleineren Schlüssel,}\qquad \text{G½: Lkw, wenn } t - l > 2\,(t - s),\qquad \text{G2: Lkw, wenn } 2\,(t - l) > t - s$$

Gibt es nur eine der beiden Klassen, ist die Regel ohne Wirkung. Ohne Landlast ist der Lauf bitgleich der Kern-Kopie dieser Demo (Kern der Reihe).
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
