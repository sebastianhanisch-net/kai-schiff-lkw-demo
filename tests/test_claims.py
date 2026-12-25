"""Jede Zahl der README und der Seite aus den vorgerechneten Werten neu gebildet (eigener Code, ohne `slk_urteile`).

Was hier gebildet wird, muss wörtlich in der README stehen (Zeilenumbrüche egal) und, wo die Seite dieselbe Zahl nennt, im Text der Seite (Streamlit-AppTest).
"""

import itertools
import math
import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import slk_constants as C
import slk_evaluation as ev

ROOT = Path(__file__).resolve().parent.parent
BETRIEBE = ("laden", "loeschen")
STERN = {"laden": 4, "loeschen": 2}
EINST = list(itertools.product(BETRIEBE, ("RAHMEN", "ATT", "STRADDLE"), (3, 6)))


def k(x, n=1):
    return ("%.*f" % (n, x)).replace(".", ",")


def tausend(x, n=0):
    ganz, _, rest = k(abs(x), n).partition(",")
    ganz = "{:,}".format(int(ganz)).replace(",", " ")
    return ("−" if x < 0 else "") + ganz + ("," + rest if rest else "")


def pm(x, n=1):
    """Mit Vorzeichen und echtem Minus."""
    return ("+" if x > 0 else "−") + k(abs(x), n)


def mittel(xs):
    return sum(xs) / len(xs)


def zeile(d, e, last, regel, feld="ganz", emp=""):
    return d["zellen"]["%s|%s|%d|%d|%s|%s" % (e[0], e[1], e[2], last, "A" if last == 0 else regel, emp)][feld]


def m(d, e, last, regel, feld="ganz", emp=""):
    return mittel(zeile(d, e, last, regel, feld, emp))


def verlust(d, e, last, regel="A", emp=""):
    return 100 * (m(d, e, 0, "A") - m(d, e, last, regel, "ganz", emp)) / m(d, e, 0, "A")


def pp(d, e, last, a, b):
    return 100 * (m(d, e, last, a) - m(d, e, last, b)) / m(d, e, 0, "A")


def bis(xs, n=1):
    return "%s bis %s" % (tausend(min(xs), n), tausend(max(xs), n))


@pytest.fixture(scope="module")
def d():
    import slk_evaluation

    return slk_evaluation.lade_precomputed()


@pytest.fixture(scope="module")
def text():
    return " ".join((ROOT / "README.md").read_text(encoding="utf-8").split())


@pytest.fixture(scope="module")
def seite():
    """Alle Texte der Seite (Markdown, Meldungen, Beschriftungen) beim Start, in einer Zeichenkette."""
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=300)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    teile = [x.value for x in (*at.markdown, *at.caption, *at.info, *at.success, *at.warning, *at.error)]
    return " ".join(" ".join(teile).split())


def da(text, *teile):
    for t in teile:
        assert t in text, t


# ------------------------------------------------------------------ Raster

def test_raster(d, text):
    assert len(d["zellen"]) == 234 and len(d["seeds"]) == 50 and d["seeds"][0] == 8000 and d["seeds"][-1] == 8049
    da(text, "234 Einstellungen", "je 50 Zufalls-Seeds (8000 bis 8049)", "11 700 Läufe", "234 Einstellungen × 50 Zufalls-Seeds")
    assert 234 * 50 == 11_700
    # Brückengrenze: gleich für alle Zellen eines Betriebs und aller Bauarten, im Mittel 39,6
    g = {tuple(z["g"]) for z in d["zellen"].values()}
    assert len(g) == 1, "die Brückengrenze hängt nur an den gezogenen Dauern der Brücke"
    assert k(mittel(next(iter(g)))) == "39,6"
    da(text, "im Mittel über die Zufalls-Seeds 39,6 Container je Brückenstunde")


# ------------------------------------------------------------------ die Aussagen

def deutlich(d, e):
    a, b = zeile(d, e, 0, "A"), zeile(d, e, STERN[e[0]], "A")
    df = [x - y for x, y in zip(a, b, strict=True)]
    md = mittel(df)
    se = math.sqrt(sum((x - md) ** 2 for x in df) / 49) / math.sqrt(50)
    return md >= 0.02 * mittel(a) and md >= 2 * se


def test_f1_landlast_kostet_umschlag(d, text, seite):
    assert all(deutlich(d, e) for e in EINST)
    laden = bis([verlust(d, e, 4) for e in EINST if e[0] == "laden"])
    loeschen = bis([verlust(d, e, 2) for e in EINST if e[0] == "loeschen"])
    assert (laden, loeschen) == ("16,8 bis 17,7", "5,0 bis 9,4")
    da(text, "beim Laden %s %%, beim Löschen %s %%" % (laden, loeschen), "in 12 von 12 Einstellungen deutlich")
    da(seite, "in 12 von 12 Einstellungen deutlich Umschlag", "beim Laden %s %%; beim Löschen %s %%" % (laden, loeschen))
    last8 = bis([verlust(d, e, 8) for e in EINST])
    assert last8 == "34,7 bis 38,9"
    da(text, "Bei Last 8 sind es %s %%" % last8)


def mittl_verlust(d, betrieb, last):
    return mittel([verlust(d, e, last) for e in EINST if e[0] == betrieb])


def test_f2_laden_gegen_loeschen(d, text):
    laden = mittl_verlust(d, "laden", 8)
    loeschen = mittl_verlust(d, "loeschen", 4)
    assert laden - loeschen >= 2.0
    da(text, "%s %% (Laden, Last 8) gegen %s %% (Löschen, Last 4)" % (k(laden), k(loeschen)))


def test_f2_gilt_nur_beim_gewaehlten_lastpaar(d, text):
    """Bei gleicher Lkw-Zahl verlieren Laden und Löschen ähnlich viel; der Vorsprung des Ladens ist ein Ergebnis des Lastpaars (Laden 8, Löschen 4)."""
    unterschied = {la: mittl_verlust(d, "laden", la) - mittl_verlust(d, "loeschen", la) for la in (4, 8)}
    paar = mittl_verlust(d, "laden", 8) - mittl_verlust(d, "loeschen", 4)
    assert abs(unterschied[4]) < 0.5 and abs(unterschied[8]) < 3.0 and paar > 5 * abs(unterschied[8])
    da(text, "Last 4: %s %% gegen %s %%; Last 8: %s %% gegen %s %%" % (k(mittl_verlust(d, "laden", 4)), k(mittl_verlust(d, "loeschen", 4)),
                                                                 k(mittl_verlust(d, "laden", 8)), k(mittl_verlust(d, "loeschen", 8))))
    da(text, "nur, wenn das Laden die doppelte Lkw-Zahl bekommt", "nur bei dem gewählten Lastpaar: Laden 8, Löschen 4")
    assert (k(mittl_verlust(d, "laden", 4)), k(mittl_verlust(d, "loeschen", 4)), k(mittl_verlust(d, "laden", 8)), k(mittl_verlust(d, "loeschen", 8))) == ("17,4", "17,4", "35,3", "37,6")


def test_f2_auslastung_der_beiden_lasten_nur_grob_gleich(d, text):
    def ausl(b, la):
        return mittel([100 * (m(d, e, la, "A", "ausl_see") + m(d, e, la, "A", "ausl_land")) for e in EINST if e[0] == b])

    laden, loeschen = ausl("laden", 8), ausl("loeschen", 4)
    assert (k(laden, 0), k(loeschen, 0)) == ("79", "87") and loeschen - laden > 5
    da(text, "im Mittel %s %% beim Laden mit Last 8, %s %% beim Löschen mit Last 4" % (k(laden, 0), k(loeschen, 0)), "stimmt nur grob überein")


def test_f3_f4_wer_zahlt(d, text, seite):
    p = [pp(d, e, STERN[e[0]], "S", "L") for e in EINST]
    assert all(m(d, e, STERN[e[0]], "S") >= m(d, e, STERN[e[0]], "L") for e in EINST)
    s = [m(d, e, STERN[e[0]], "S", "kran") for e in EINST]
    l = [m(d, e, STERN[e[0]], "L", "kran") for e in EINST]
    assert all(b <= 0.5 * a for a, b in zip(s, l, strict=True))
    da(text, "im Mittel %s Prozentpunkte über" % k(mittel(p)), "(je Einstellung %s)" % bis(p), "%s s auf den Kran" % bis(l, 0), "%s s;" % bis(s, 0))
    da(seite, "im Mittel %s Prozentpunkte" % k(mittel(p)), "%s Pp" % bis(p), "(%s s gegen %s s)" % (bis(l, 0), bis(s, 0)), "in 12 von 12 Einstellungen ist er mindestens so hoch")
    assert (k(mittel(p)), bis(p), bis(l, 0), bis(s, 0)) == ("12,4", "5,1 bis 19,1", "66 bis 81", "438 bis 3 303")


def stau(d, e, last, regel):
    """Zeit vor dem Landplatz (Schlange): Verweilzeit minus Wartezeit auf den Kran (die Wartezeit zählt erst ab dem Landplatz)."""
    return m(d, e, last, regel, "verweil") - m(d, e, last, regel, "kran")


def test_f4_loeschen_schiff_vor_land_ist_rueckstau(d, text, seite):
    loeschen = [e for e in EINST if e[0] == "loeschen"]
    s = sorted(round(m(d, e, 2, "S", "kran")) for e in loeschen)
    assert (s[0], s[1], s[-1]) == (613, 2440, 3303)
    da(text, "(2 440 bis 3 303 s; ATT mit 3 Fahrzeugen: 613 s) schon bei Last* ein Zeichen von Überlast (Rückstau vor den Landplätzen)")
    da(seite, "Beim Löschen sind die hohen Wartezeiten bei „Schiff vor Land“ schon bei Last* ein Zeichen von Überlast (Rückstau vor den Landplätzen)")
    for e in loeschen:
        if (e[1], e[2]) == ("ATT", 3):
            assert stau(d, e, 2, "S") < 2 * stau(d, e, 2, "A")          # dort nur ein kleiner Stau: die Ausnahme in der README
        else:
            assert stau(d, e, 2, "S") > 5 * stau(d, e, 2, "A"), e        # sonst ein Vielfaches des Staus bei „Älteste zuerst“ (und „Land vor Schiff“)
        assert stau(d, e, 2, "A") < 1.1 * stau(d, e, 2, "L") + 5, e


def test_grenzen_ueberlast_haengt_von_der_regel_ab(d, text, seite):
    """Überlast (Rückstau vor den Landplätzen): „Schiff vor Land“ beim Löschen schon bei Last*, beim Laden bei Last 8; „Älteste zuerst“ und „Land vor Schiff“ kaum."""
    laden = [e for e in EINST if e[0] == "laden"]
    loeschen = [e for e in EINST if e[0] == "loeschen" and (e[1], e[2]) != ("ATT", 3)]
    assert all(stau(d, e, 8, "S") > 4 * stau(d, e, 4, "S") for e in laden)          # Laden, S: bei Last 8 ein Vielfaches des Staus bei Last*
    assert all(stau(d, e, 8, "S") > 4 * stau(d, e, 8, "A") for e in laden)           # und weit über dem der anderen Regeln
    for e in EINST:
        la = STERN[e[0]]
        for r in ("A", "L"):
            assert stau(d, e, 8, r) < 300, (e, r)                                         # bei Last 8 nur ein kleiner Stau
        if e[0] == "loeschen":
            for r in ("A", "L"):
                assert stau(d, e, 4, r) < 1.1 * stau(d, e, la, r) + 5, (e, r)             # Löschen, Last 4: kein Rückstau über Last* hinaus
    assert all(stau(d, e, 2, "S") > 5 * stau(d, e, 2, "A") for e in loeschen)
    da(text, "Bei „Schiff vor Land“ zeigt das Löschen schon bei Last* einen Rückstau vor den Landplätzen (ATT mit 3 Fahrzeugen ausgenommen), das Laden bei Last 8, gedeutet als Überlast",
       "Bei „Älteste zuerst“ und „Land vor Schiff“ gibt es beim Löschen mit Last 4 keinen Rückstau vor den Landplätzen und bei Last 8 nur einen kleinen")
    da(seite, "Bei „Schiff vor Land“ zeigt das Löschen schon bei Last* einen Rückstau vor den Landplätzen, das Laden bei Last 8, gedeutet als Überlast", "gibt es beim Löschen mit Last 4 keinen Rückstau vor den Landplätzen und bei Last 8 nur einen kleinen",
       "Bei Überlast (bei „Schiff vor Land“ beim Löschen schon bei Last*, beim Laden bei Last 8)")


def test_f5_wer_wartet_auf_wen(d, text, seite):
    zust = ("S", "H", "L", "frei")
    lkw = [(m(d, e, STERN[e[0]], "L", "ml_S") + m(d, e, STERN[e[0]], "L", "ml_H")) / sum(m(d, e, STERN[e[0]], "L", "ml_" + z) for z in zust) for e in EINST]
    see = [m(d, e, STERN[e[0]], "S", "ms_L") / sum(m(d, e, STERN[e[0]], "S", "ms_" + z) for z in zust) for e in EINST]
    assert all(x >= 0.5 for x in lkw) and all(x <= 0.25 for x in see)
    a, b = bis([100 * x for x in lkw], 0), bis([100 * x for x in see], 0)
    assert (a, b) == ("50 bis 80", "2 bis 19")
    da(text, "%s %% ihrer Wartezeit hinter einem Schiffsauftrag" % a, "warten die Schiffsaufträge %s %% hinter einem Landauftrag" % b)
    da(seite, "(%s %% der Wartezeit)" % a, "in 12 von 12 (%s %%)" % b)


def test_f6_kein_kompromiss(d, text, seite):
    ok = 0
    abstand, anteil = {"G½": [], "G2": []}, {"G½": [], "G2": []}
    for e in EINST:
        la = STERN[e[0]]
        gut = False
        for r in ("G½", "G2"):
            a = pp(d, e, la, "S", r)
            v = m(d, e, la, r, "kran") / m(d, e, la, "S", "kran")
            abstand[r].append(a)
            anteil[r].append(100 * v)
            gut = gut or (a <= 1.0 and v <= 0.5)
        ok += gut
    assert ok == 0
    da(text, "In 12 von 12 Einstellungen erfüllt keine der beiden Mischregeln beides", "bei G½ %s Pp, bei G2 %s Pp" % (bis(abstand["G½"]), bis(abstand["G2"])),
       "bei %s %% bzw. %s %% der von" % (bis(anteil["G½"], 0), bis(anteil["G2"], 0)))
    da(seite, "In 12 von 12 Einstellungen erfüllt keine der beiden Mischregeln beides", "%s Pp" % bis(abstand["G½"]), "%s Pp" % bis(abstand["G2"]), "%s %% bzw. %s %%" % (bis(anteil["G½"], 0), bis(anteil["G2"], 0)))


def test_f7_vorrang_spart_wartezeit(d, text, seite):
    s = [m(d, e, STERN[e[0]], "S", "C") for e in EINST]
    l = [m(d, e, STERN[e[0]], "L", "C") for e in EINST]
    assert not any(abs(a - b) / min(a, b) <= 0.10 for a, b in zip(s, l, strict=True)) and all(b < a for a, b in zip(s, l, strict=True))
    assert (bis(l, 0), bis(s, 0)) == ("126 bis 382", "202 bis 612")
    da(text, "(%s s gegen %s s)" % (bis(l, 0), bis(s, 0)), "In 12 von 12 Einstellungen unterscheidet sie sich um mehr")
    da(seite, "(%s s gegen %s s)" % (bis(l, 0), bis(s, 0)))


def test_f8_ueberlast_ohne_knie(d, text, seite):
    v = [m(d, e, 8, "A", "kran") / m(d, e, STERN[e[0]], "A", "kran") for e in EINST]
    assert not any(x >= 3 for x in v)
    da(text, "In 0 von 12 Einstellungen; das Verhältnis liegt zwischen %s und %s" % (k(min(v)), k(max(v))))
    da(seite, "das %s- bis %s-fache" % (k(min(v)), k(max(v))), "in 0 von 12 Einstellungen erreicht", "zwischen %s und %s" % (k(min(v)), k(max(v))))
    assert (k(min(v)), k(max(v))) == ("1,6", "1,9")


def test_f8_knie_bei_schiff_vor_land_nur_in_der_verweilzeit(d, text, seite):
    kran = [m(d, e, 8, "S", "kran") / m(d, e, STERN[e[0]], "S", "kran") for e in EINST]
    verweil = [m(d, e, 8, "S", "verweil") / m(d, e, STERN[e[0]], "S", "verweil") for e in EINST]
    assert not any(x >= 3 for x in kran) and sum(x >= 3 for x in verweil) == 11
    satz = ("Bei „Schiff vor Land“ ist die Verweilzeit bei Last 8 das %s- bis %s-fache der bei Last* (mindestens das Dreifache in 11 von 12), die Wartezeit auf den Kran das %s- bis %s-fache: "
            "Das Dreifache erreicht dort nur die Verweilzeit, nicht die Wartezeit auf den Kran (die Verweilzeit ist bei Überlast zum Teil an die Lauflänge gebunden)" % (k(min(verweil)), k(max(verweil)), k(min(kran)), k(max(kran))))
    da(text, satz, "(bei „Älteste zuerst“, Wartezeit auf den Kran)")
    da(seite, satz, "(bei „Älteste zuerst“, Wartezeit auf den Kran)")
    assert (k(min(verweil)), k(max(verweil)), k(min(kran)), k(max(kran))) == ("2,8", "5,6", "0,6", "2,1")
    # beim Löschen ist Last 8 das Vierfache von Last* (Preset „Überlast“ nennt das)
    assert STERN["laden"] * 2 == 8 and STERN["loeschen"] * 4 == 8
    assert "beim Laden doppelt so viel wie Last*, beim Löschen das Vierfache" in C.PRESET_HELP["Überlast"]


def test_f9_fahrzeugfrage(d, text, seite):
    def gewinn(b, bt, la):
        return mittel([100 * (x6 - x3) / x3 for x3, x6 in zip(zeile(d, (b, bt, 3), la, "A"), zeile(d, (b, bt, 6), la, "A"), strict=True)])

    unterschied = [gewinn(b, bt, 0) - gewinn(b, bt, STERN[b]) for b in BETRIEBE for bt in ("RAHMEN", "ATT", "STRADDLE")]
    assert not any(x >= 1.0 for x in unterschied)
    da(text, "In 0 von 6 Kombinationen aus Betrieb und Bauart; der Unterschied liegt zwischen %s und %s Pp" % (pm(min(unterschied)), pm(max(unterschied))))
    da(seite, "In 0 von 6 Kombinationen aus Betrieb und Bauart", "zwischen %s und %s Pp" % (pm(min(unterschied)), pm(max(unterschied))))
    assert (pm(min(unterschied)), pm(max(unterschied))) == ("−4,3", "+0,5")


def test_f10_annahmen(d, text, seite):
    mehr = {}
    for b in BETRIEBE:
        e = (b, "RAHMEN", 6)
        mehr[b] = 100 * (m(d, e, STERN[b], "A", "kran", "E7") / m(d, e, STERN[b], "A", "kran") - 1)
        for emp in ("",) + tuple("E%d" % i for i in range(1, 8)):
            w = {r: m(d, e, STERN[b], r, "kran", emp) for r in ("S", "A", "L")}
            assert w["L"] < w["A"] < w["S"], (b, emp)
    assert mehr["laden"] < 10 and mehr["loeschen"] < 10
    da(text, "Es verlängert sie beim Laden um %s %% und beim Löschen um %s %%" % (k(mehr["laden"]), k(mehr["loeschen"])), "bleibt bei allen 7 Änderungen")
    da(seite, "um %s %% beim Laden und %s %% beim Löschen" % (k(mehr["laden"]), k(mehr["loeschen"])), "bleibt bei allen 7 Änderungen in beiden Betrieben bestehen")


def bootstrap(d, b, wiederholungen=2000, zufall=1):
    """Eigener Code: gepaartes Bootstrap-Intervall (95 %) der Verlängerung durch das Spitzenprofil, Ä, Last*, Rahmen, 6 Fahrzeuge."""
    import random

    e = (b, "RAHMEN", 6)
    flach, spitze = zeile(d, e, STERN[b], "A", "kran"), zeile(d, e, STERN[b], "A", "kran", "E7")
    rng, n, ergebnis = random.Random(zufall), len(flach), []
    for _ in range(wiederholungen):
        idx = [int(rng.random() * n) for _ in range(n)]
        ergebnis.append(100 * (sum(spitze[i] for i in idx) / sum(flach[i] for i in idx) - 1))
    ergebnis.sort()
    return ergebnis[int(0.025 * wiederholungen)], ergebnis[int(0.975 * wiederholungen) - 1]


def test_f10a_schwelle_liegt_in_der_streuung(d, text, seite):
    """Beim Laden 9,9 %, beim Löschen 8,0 % gegen die Schwelle 10 %: Beide Intervalle über die Zufalls-Seeds enthalten die Schwelle."""
    laden, loeschen = bootstrap(d, "laden"), bootstrap(d, "loeschen")
    assert laden[0] < 10 < laden[1] and loeschen[0] < 10 < loeschen[1]
    ausgabe = (k(laden[0]), k(laden[1]), k(loeschen[0]), k(loeschen[1]))
    assert ausgabe == ("7,5", "12,3", "5,3", "11,0")
    satz = "(Bootstrap-Intervall, 95 %%, über die Zufalls-Seeds: Laden %s bis %s %%, Löschen %s bis %s %%); die Schwelle von 10 %% liegt in beiden Betrieben innerhalb der Streuung" % ausgabe
    da(text, satz)
    da(seite, satz)
    da(text, "um 9,9 % (Laden) und 8,0 % (Löschen), bei deutlicher Streuung (siehe F10a)", "(beim Laden knapp: 9,9 % gegen die Schwelle von 10 %)")


def test_f11_kein_stillstand(d, text, seite):
    z = d["zellen"].values()
    assert sum(s != 0 for c in z for s in c["status"]) == 0 and sum(f for c in z for f in c["funde"]) == 0 and all(c["fehler"] == [] for c in z)
    langst = max(x for c in z for x in c["dauer_h"])
    assert langst < 100 and k(langst) == "38,0"
    da(text, "0 von 11 700 Läufen verklemmt", "der längste Lauf dauert %s h" % k(langst), "von 36 h auf 100 h")
    da(seite, "Der längste Lauf dauert %s h" % k(langst), "auf 100 h angehoben", "In den vorgerechneten 11 700 Läufen")


def test_auslastung_des_krans(d, text):
    a = [100 * (m(d, e, STERN[e[0]], "A", "ausl_see") + m(d, e, STERN[e[0]], "A", "ausl_land")) for e in EINST]
    assert bis(a, 0) == "67 bis 90"
    da(text, "zu %s %% der Zeit (Schiffs- und Landaufträge zusammen)" % bis(a, 0))


def test_ein_landplatz(d, text):
    e = ("laden", "RAHMEN", 6)
    standard, einer = m(d, e, 4, "S", "kran"), m(d, e, 4, "S", "kran", "E1")
    assert round(m(d, e, 4, "S", "verweil")) == round(m(d, e, 4, "S", "verweil", "E1"))
    da(text, "von %s auf %s s" % (tausend(standard), tausend(einer)), "die Verweilzeit bleibt bei %s s" % tausend(m(d, e, 4, "S", "verweil")))
    assert (round(standard), round(einer)) == (693, 291)
    # bei „Älteste zuerst“ gilt das nicht: Dort steigt die Verweilzeit
    assert m(d, e, 4, "L", "verweil") == pytest.approx(m(d, e, 4, "L", "verweil", "E1"))
    ae, ae1 = m(d, e, 4, "A", "verweil"), m(d, e, 4, "A", "verweil", "E1")
    assert (round(ae), round(ae1)) == (348, 438)
    da(text, "(bei „Älteste zuerst“ steigt die Verweilzeit dagegen von %d auf %d s)" % (round(ae), round(ae1)))


# ------------------------------------------------------------------ Seite: Texte, die Schwellen und Konstanten nennen

def test_schwellen_in_der_seite(seite, text):
    da(seite, "Laden 4, Löschen 2 Lkw je Stunde und Block", "mindestens %d %% des Umschlags ohne Landlast und mindestens %d Standardfehler" % (C.DEUTLICH_PROZENT, C.DEUTLICH_SE),
       "Schwelle: mindestens 9 von 12 Einstellungen")
    da(text, "mindestens 2 % Unterschied und mindestens 2 Standardfehler")
    assert (C.LASTSTERN["laden"], C.LASTSTERN["loeschen"]) == (4, 2)


def test_verfehlte_aussagen_stehen_auf_der_seite_und_in_der_readme(seite, text):
    for kuerzel in ("F6", "F7", "F8", "F9", "F10a"):
        assert re.search(r"\| %s \|" % kuerzel, text), kuerzel
        assert "| %s |" % kuerzel in seite, kuerzel
    da(text, "Nicht bestanden** haben F6, F7, F8, F9 und F10 Teil a", "von 36 h auf 100 h")


def test_vorrang_gewinnt_und_verliert_die_kranwartezeit_summe_bleibt_nicht_gleich(d, text):
    """„Wer bevorzugt wird, gewinnt, und der andere zahlt“: Bei Last* mehr Umschlag für S, längere Lkw-Wartezeit, aber die arbeitsgewichtete Kranwartezeit ist bei L kleiner (F7)."""
    for e in EINST:
        la = STERN[e[0]]
        assert m(d, e, la, "S") >= m(d, e, la, "L") and m(d, e, la, "S", "kran") > m(d, e, la, "L", "kran")
        assert m(d, e, la, "L", "C") < 0.9 * m(d, e, la, "S", "C")                  # nicht nur verschoben: um mehr als 10 % kleiner
    da(text, "Wer bevorzugt wird, gewinnt, und der andere zahlt: das Schiff mit Umschlag, der Lkw mit Wartezeit", "Bei „Land vor Schiff“ ist sie kleiner (F7)",
       "wie viel das im Modell bei Last* ist")


def test_texte_nach_der_pruefung_in_readme_und_seite(text, seite):
    """Die eingeschränkten Aussagen: Kern-Kopie statt „erste Stücke“, Protokollprüfer mit anderem Code und gleichem Urheber, Bezugsgröße von „deutlich“, Landplatz auch während der Bearbeitung."""
    da(text, "bitgleich der Kern-Kopie dieser Demo (Kern der Reihe;", "gegen die früheren Stücke selbst ist das nicht geprüft",
       "vom Protokollprüfer mit eigenen Formeln und den Landsätzen (anderer Code, gleicher Urheber) geprüft",
       "die 2 % beziehen sich in F1 auf den Umschlag ohne Landlast, beim Vergleich zweier Regeln auf der Seite auf den Umschlag der zweiten Regel")
    assert "unabhängigen Protokollprüfer" not in text and "bitgleich dem der ersten Stücke" not in text
    da(seite, "bitgleich der Kern-Kopie dieser Demo (Kern der Reihe)")
    assert "bitgleich dem der ersten Stücke" not in seite


def test_landplaetze_hilfetext_zaehlt_auch_die_bearbeitung():
    quelle = (ROOT / "app.py").read_text(encoding="utf-8")
    assert "gleichzeitig einen Auftrag haben dürfen (auch während der Bearbeitung)" in quelle and "gleichzeitig auf einen Auftrag warten dürfen" not in quelle
