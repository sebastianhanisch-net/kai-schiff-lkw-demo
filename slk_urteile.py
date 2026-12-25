"""Die Aussagen der Vormessung (F1 bis F11) mit denselben Schwellen auf den vorgerechneten Werten, und die Urteils-Texte der Seite.

Die Rechnungen stehen hier als reine Funktionen auf den vorgerechneten Werten (`precomputed.json`), die Urteile (`verdict_*`) als reine Funktionen
`-> (Art, Text)` auf deren Ergebnissen; `tests/test_verdicts.py` prüft sie an handgesetzten Werten, `tests/test_kontrolle_zahlen.py` die Rechnungen gegen
die Rohdaten der Bestätigungsmessung. Last* ist Laden 4, Löschen 2 Lkw je Stunde und Block.
"""

import itertools
import math
import random

import slk_constants as C
import slk_evaluation as ev

EINST = [(b, bt, fz) for b in C.BETRIEBE for bt in C.BAUARTEN for fz in C.FLOTTEN]        # die 12 Einstellungen
S_S, S_L, S_A = "S", "L", "A"


def lst(e) -> int:
    return C.LASTSTERN[e[0]]


def reihe(d, e, last, regel, feld="ganz", emp=""):
    return ev.werte(d, e[0], e[1], e[2], last, regel, feld, emp)


def m(d, e, last, regel, feld="ganz", emp="") -> float:
    """Mittel über die Zufalls-Seeds (die beendeten Läufe)."""
    return ev.mittel(ev.beendet(reihe(d, e, last, regel, feld, emp)))


def verlust(d, e, last, regel, emp="") -> float:
    """Verlust an Umschlag in Prozent des mittleren Umschlags ohne Landlast: 100 · (Ū0 − Ū) / Ū0 (Mittel über die Zufalls-Seeds)."""
    u0 = m(d, e, 0, "A")
    return 100 * (u0 - m(d, e, last, regel, "ganz", emp)) / u0


def abstand_pp(d, e, last, regel_a, regel_b, emp="") -> float:
    """Umschlag von a minus Umschlag von b in Prozentpunkten des mittleren Umschlags ohne Landlast (Mittel über die Zufalls-Seeds)."""
    return 100 * (m(d, e, last, regel_a, "ganz", emp) - m(d, e, last, regel_b, "ganz", emp)) / m(d, e, 0, "A")


# ------------------------------------------------------------------ die elf Aussagen

def f1(d) -> list:
    """Landlast kostet Seeumschlag: Ä bei Last*; deutlich, wenn die Differenz mindestens 2 % von U0 und mindestens 2 Standardfehler beträgt. Je Einstellung."""
    aus = []
    for e in EINST:
        a, b = reihe(d, e, 0, "A"), reihe(d, e, lst(e), "A")
        diff = [x - y for x, y in zip(a, b, strict=True)]
        md, se = ev.mittel(diff), ev.standardfehler(diff)
        aus.append({"e": e, "diff": md, "se": se, "prozent": 100 * md / ev.mittel(a), "deutlich": md >= C.DEUTLICH_PROZENT / 100 * ev.mittel(a) and md >= C.DEUTLICH_SE * se})
    return aus


def f2(d) -> dict:
    """Beim Laden kostet dieselbe Überschlagsauslastung mehr als beim Löschen: Ä, Laden Last 8 gegen Löschen Last 4 (Verlust je Einstellung, Mittel)."""
    laden = [verlust(d, e, 8, "A") for e in EINST if e[0] == "laden"]
    loeschen = [verlust(d, e, 4, "A") for e in EINST if e[0] == "loeschen"]
    return {"laden": ev.mittel(laden), "loeschen": ev.mittel(loeschen), "laden_je": laden, "loeschen_je": loeschen}


def f3(d) -> dict:
    """Schiffsvorrang schützt die Seeseite: U(S) − U(L) in Pp bei Last*, je Einstellung."""
    pp = [abstand_pp(d, e, lst(e), "S", "L") for e in EINST]
    return {"pp": pp, "mittel": ev.mittel(pp), "s_ge_l": sum(m(d, e, lst(e), "S") >= m(d, e, lst(e), "L") for e in EINST)}


def f4(d) -> dict:
    """Landvorrang schützt die Lkw: Wartezeit der Lkw auf den Kran bei L höchstens halb so lang wie bei S (Last*)."""
    s = [m(d, e, lst(e), "S", "kran") for e in EINST]
    l = [m(d, e, lst(e), "L", "kran") for e in EINST]
    return {"s": s, "l": l, "halb": sum(b <= 0.5 * a for a, b in zip(s, l, strict=True))}


def anteile(d, e, last, regel) -> tuple:
    """(Anteil der Lkw-Kranwartezeit unter einem Schiffsauftrag samt Halten, Anteil der Schiffs-Kranwartezeit unter einem Landauftrag)."""
    ml = {z: m(d, e, last, regel, "ml_" + z) for z in ev.MATRIX_ZUSTAENDE}
    ms = {z: m(d, e, last, regel, "ms_" + z) for z in ev.MATRIX_ZUSTAENDE}
    return (ml["S"] + ml["H"]) / sum(ml.values()), ms["L"] / sum(ms.values())


def f5(d) -> dict:
    """„Nicht unterbrechend“ bremst auch den Bevorzugten: bei L mindestens 50 % der Lkw-Wartezeit unter einem Schiffsauftrag, bei S höchstens 25 % der Schiffs-Wartezeit unter einem Landauftrag."""
    lkw = [anteile(d, e, lst(e), "L")[0] for e in EINST]
    see = [anteile(d, e, lst(e), "S")[1] for e in EINST]
    return {"lkw": lkw, "see": see, "a": sum(x >= 0.5 for x in lkw), "b": sum(x <= 0.25 for x in see), "beides": sum(x >= 0.5 and y <= 0.25 for x, y in zip(lkw, see, strict=True))}


def f6(d) -> dict:
    """Es gibt einen Kompromiss: G½ oder G2 mit U ≥ U(S) − 1 Pp und Lkw-Wartezeit höchstens halb so lang wie bei S (Last*). Je Mischregel der Abstand zu S und das Verhältnis."""
    je, ok = {}, 0
    for e in EINST:
        zeile = {}
        for r in ("G½", "G2"):
            zeile[r] = (abstand_pp(d, e, lst(e), "S", r), m(d, e, lst(e), r, "kran") / m(d, e, lst(e), "S", "kran"))
        je[e] = zeile
        ok += any(a <= 1.0 and v <= 0.5 for a, v in zeile.values())
    return {"je": je, "ok": ok}


def f7(d) -> dict:
    """Ein Vorrang verlagert nur, er spart nicht: Die arbeitsgewichtete Kranwartezeit C bei S und L unterscheidet sich um höchstens 10 % (auf das Kleinere bezogen); Anzahl der Einstellungen."""
    c = [(m(d, e, lst(e), "S", "C"), m(d, e, lst(e), "L", "C")) for e in EINST]
    return {"c": c, "n_klein": sum(abs(s - l) / min(s, l) <= 0.10 for s, l in c), "l_kleiner": sum(l < s for s, l in c)}


def f8(d) -> dict:
    """Überlast hat ein Knie: Lkw-Wartezeit bei Last 8 mindestens dreimal so lang wie bei Last* (Ä)."""
    v = [m(d, e, 8, "A", "kran") / m(d, e, lst(e), "A", "kran") for e in EINST]
    return {"verhaeltnis": v, "n": sum(x >= 3 for x in v)}


def f8_schiff_vor_land(d) -> dict:
    """Zum Vergleich mit F8: Last 8 gegen Last* bei „Schiff vor Land“, für die Wartezeit auf den Kran und für die Verweilzeit der Lkw (je Einstellung)."""
    kran = [m(d, e, 8, "S", "kran") / m(d, e, lst(e), "S", "kran") for e in EINST]
    verweil = [m(d, e, 8, "S", "verweil") / m(d, e, lst(e), "S", "verweil") for e in EINST]
    return {"kran": kran, "verweil": verweil, "n_verweil": sum(x >= 3 for x in verweil)}


def streuung_f10(d, betrieb: str, wiederholungen: int = 2000, zufall: int = 1) -> tuple:
    """Bootstrap-Intervall (95 %) über die Zufalls-Seeds, gepaart, für die Verlängerung der Lkw-Wartezeit durch das Spitzenprofil (Ä, Last*, Rahmen, 6 Fahrzeuge), in Prozent.
    Der Zufall ist fest (`zufall`), damit die Seite jedes Mal dieselben Zahlen zeigt."""
    e = (betrieb, C.EMP_BAUART, C.EMP_FLOTTE)
    flach, spitze = reihe(d, e, lst(e), "A", "kran"), reihe(d, e, lst(e), "A", "kran", "E7")
    n, rng = len(flach), random.Random(zufall)
    ergebnis = []
    for _ in range(wiederholungen):
        idx = [int(rng.random() * n) for _ in range(n)]
        ergebnis.append(100 * (sum(spitze[i] for i in idx) / sum(flach[i] for i in idx) - 1))
    ergebnis.sort()
    return ergebnis[int(0.025 * wiederholungen)], ergebnis[int(0.975 * wiederholungen) - 1]


def f9(d) -> dict:
    """Die Fahrzeugfrage verschiebt sich: Gewinn von 6 gegen 3 Fahrzeuge (Ä) bei Last* um mindestens 1 Pp kleiner als bei Last 0; je (Betrieb, Bauart)."""
    je = {}
    for b, bt in itertools.product(C.BETRIEBE, C.BAUARTEN):
        def gewinn(last):
            return ev.mittel([100 * (x6 - x3) / x3 for x3, x6 in zip(ev.werte(d, b, bt, 3, last, "A"), ev.werte(d, b, bt, 6, last, "A"), strict=True)])
        je[(b, bt)] = (gewinn(0), gewinn(C.LASTSTERN[b]))
    return {"je": je, "n": sum(g0 - gl >= 1.0 for g0, gl in je.values())}


def f10(d) -> dict:
    """Spitzen verschlechtern bei gleicher mittlerer Last (E7, Rahmen, 6 Fahrzeuge, Last*): (a) Lkw-Wartezeit bei Ä mit Spitze mindestens 10 % länger als flach in beiden Betrieben;
    (b) die Reihenfolge L < Ä < S bleibt."""
    je = {}
    for b in C.BETRIEBE:
        e = (b, C.EMP_BAUART, C.EMP_FLOTTE)
        flach = {r: m(d, e, lst(e), r, "kran") for r in C.EMP_REGELN}
        spitze = {r: m(d, e, lst(e), r, "kran", "E7") for r in C.EMP_REGELN}
        je[b] = (flach, spitze)
    mehr = {b: 100 * (sp["A"] / fl["A"] - 1) for b, (fl, sp) in je.items()}
    return {"je": je, "mehr": mehr, "a": all(x >= 10 for x in mehr.values()),
            "b": all(f["L"] < f["A"] < f["S"] and s["L"] < s["A"] < s["S"] for f, s in je.values())}


def f11(d) -> dict:
    """Kein Stillstand, kein verlorener Lkw: keiner verklemmt, kein Fehler, kein Lauf über 100 h, keine Funde des Prüfers."""
    zellen = d["zellen"].values()
    status = [s for z in zellen for s in z["status"]]
    laenge = [x for z in zellen for x in z["dauer_h"] if x is not None]
    return {"laeufe": len(status), "verklemmt": sum(s == ev.STATUS_VERKLEMMT for s in status), "fehler": sum(s == ev.STATUS_FEHLER for s in status) + sum(len(z["fehler"]) for z in zellen),
            "ueber": sum(x >= C.LAUFLAENGE_H for x in laenge), "funde": sum(f for z in zellen for f in z["funde"] if f is not None), "laengster": max(laenge),
            "mit_lkw": sum(sum(n is not None and n > 0 for n in z["n_lkw"]) for z in zellen)}


def erfuellt(d) -> dict:
    """Die elf Aussagen mit ihren Schwellen: wahr, wenn erfüllt."""
    r1, r2, r3, r4, r5, r6 = f1(d), f2(d), f3(d), f4(d), f5(d), f6(d)
    r7, r8, r9, r10, r11 = f7(d), f8(d), f9(d), f10(d), f11(d)
    return {"F1": sum(x["deutlich"] for x in r1) >= 9, "F2": r2["laden"] - r2["loeschen"] >= 2.0, "F3": r3["mittel"] >= 1.0 and r3["s_ge_l"] >= 9, "F4": r4["halb"] >= 9,
            "F5": r5["beides"] >= 9, "F6": r6["ok"] >= 9, "F7": r7["n_klein"] >= 9, "F8": r8["n"] >= 9, "F9": r9["n"] >= 4, "F10a": r10["a"], "F10b": r10["b"],
            "F11": not (r11["verklemmt"] or r11["fehler"] or r11["ueber"] or r11["funde"])}


# ------------------------------------------------------------------ Urteile der Seite: reine Funktionen auf den Ergebnissen oben, jede gibt (Art, Text) zurück

MEHRHEIT = 9                                    # „in mindestens 9 von 12 Einstellungen“ (Schwelle der Vormessung)
K = ev.komma


def _spanne(xs, stellen=1, einheit="") -> str:
    lo, hi = min(xs), max(xs)
    return "%s bis %s%s" % (ev.tausend(lo, stellen), ev.tausend(hi, stellen), (" " + einheit) if einheit else "")


BEIM = {"laden": "beim Laden", "loeschen": "beim Löschen"}


def verdict_kosten(r1: list):
    """Experiment 1. `r1`: Ergebnis von `f1` (je Einstellung die Differenz in Prozent des Umschlags ohne Landlast bei Ä und Last*)."""
    n = sum(x["deutlich"] for x in r1)
    teile = ["%s %s %%" % (BEIM[b], _spanne([x["prozent"] for x in r1 if x["e"][0] == b])) for b in C.BETRIEBE if any(x["e"][0] == b for x in r1)]
    text = ("Bei Last* (Laden %d, Löschen %d Lkw je Stunde und Block) und der Regel „%s“ kostet die Landlast in %d von %d Einstellungen deutlich Umschlag "
            "(mindestens %d %% des Umschlags ohne Landlast und mindestens %d Standardfehler): %s."
            % (C.LASTSTERN["laden"], C.LASTSTERN["loeschen"], C.REGEL_NAME["A"], n, len(r1), C.DEUTLICH_PROZENT, C.DEUTLICH_SE, "; ".join(teile)))
    return ("success" if n >= MEHRHEIT else "info"), text


def verdict_zahlt(r3: dict, r4: dict):
    """Experiment 2. `r3`: Ergebnis von `f3`, `r4`: von `f4` (beide bei Last*)."""
    n = len(r3["pp"])
    text = ("Bei Last*: Mit „%s“ liegt der Umschlag im Mittel %s Prozentpunkte (des Umschlags ohne Landlast) über dem mit „%s“ (je Einstellung %s), und in %d von %d "
            "Einstellungen ist er mindestens so hoch. Die Lkw warten bei „%s“ auf den Kran in %d von %d Einstellungen höchstens halb so lang wie bei „%s“ "
            "(%s s gegen %s s)."
            % (C.REGEL_NAME["S"], K(r3["mittel"]), C.REGEL_NAME["L"], _spanne(r3["pp"], 1, "Pp"), r3["s_ge_l"], n,
               C.REGEL_NAME["L"], r4["halb"], n, C.REGEL_NAME["S"], _spanne(r4["l"], 0), _spanne(r4["s"], 0)))
    ok = r3["mittel"] >= 1.0 and r3["s_ge_l"] >= MEHRHEIT and r4["halb"] >= MEHRHEIT
    return ("success" if ok else "info"), text


def verdict_wartet(r5: dict):
    """Experiment 3. `r5`: Ergebnis von `f5` (Anteil der Wartezeit unter dem anderen Auftrag, bei Last*)."""
    n = len(r5["lkw"])
    text = ("Das Verfahren unterbricht keinen laufenden Auftrag. Darum wartet auch der Bevorzugte: Bei „%s“ verbringen die Lkw in %d von %d Einstellungen mindestens die Hälfte ihrer "
            "Wartezeit hinter einem Schiffsauftrag (%s %% der Wartezeit); bei „%s“ warten Schiffsaufträge höchstens zu einem Viertel hinter einem Landauftrag in %d von %d "
            "(%s %%)."
            % (C.REGEL_NAME["L"], r5["a"], n, _spanne([100 * x for x in r5["lkw"]], 0), C.REGEL_NAME["S"], r5["b"], n, _spanne([100 * x for x in r5["see"]], 0)))
    return ("success" if r5["beides"] >= MEHRHEIT else "info"), text


def verdict_ueberlast(r8: dict):
    """Experiment 4. `r8`: Ergebnis von `f8` (Lkw-Wartezeit bei Last 8 durch die bei Last*, Regel Ä)."""
    v = r8["verhaeltnis"]
    text = "Bei Last 8 ist die Wartezeit der Lkw mit „%s“ je nach Einstellung das %s- bis %s-fache der Wartezeit bei Last*. " % (C.REGEL_NAME["A"], K(min(v)), K(max(v)))
    if r8["n"] >= MEHRHEIT:
        return "warning", text + "In %d von %d Einstellungen mindestens das Dreifache: Die Anlage kippt bei Überlast." % (r8["n"], len(v))
    return "info", text + "Das Dreifache, ab dem vor der Messung ein Knie (Kippen der Anlage) erwartet war, wird in %d von %d Einstellungen erreicht." % (r8["n"], len(v))


def verdict_annahmen(f10: dict, rang: bool, n_aenderungen: int):
    """Experiment 5. `f10`: Ergebnis von `f10`; `rang`: bei allen Änderungen und beiden Betrieben gilt L < Ä < S für die Lkw-Wartezeit."""
    mehr = f10["mehr"]
    zahlen = " und ".join("%s %% %s" % (K(mehr[b]), BEIM[b]) for b in C.BETRIEBE)
    reihenfolge = ("Die Reihenfolge „%s“ vor „%s“ vor „%s“ bei der Lkw-Wartezeit bleibt bei allen %d Änderungen in beiden Betrieben bestehen."
                   % (C.REGEL_NAME["L"], C.REGEL_NAME["A"], C.REGEL_NAME["S"], n_aenderungen) if rang else
                   "Die Reihenfolge „%s“ vor „%s“ vor „%s“ bei der Lkw-Wartezeit bleibt nicht bei allen %d Änderungen bestehen." %
                   (C.REGEL_NAME["L"], C.REGEL_NAME["A"], C.REGEL_NAME["S"], n_aenderungen))
    return ("success" if rang else "warning"), "%s Das Spitzenprofil verlängert die Lkw-Wartezeit bei „%s“ um %s." % (reihenfolge, C.REGEL_NAME["A"], zahlen)


AUSSAGE = {"F1": "Die Landlast kostet Umschlag", "F3": "Schiffsvorrang schützt die Seeseite", "F4": "Landvorrang schützt die Lkw"}


def verdict_alle(erf: dict, n: int):
    """Experiment 6. `erf`: `erfuellt` (nur F1, F3, F4 werden gelesen); `n`: Zahl der Einstellungen."""
    fehlt = [name for name in ("F1", "F3", "F4") if not erf[name]]
    if not fehlt:
        return "success", ("Die drei Hauptaussagen gelten (Schwelle: mindestens %d von %d Einstellungen): Die Landlast kostet Umschlag, Schiffsvorrang schützt die Seeseite, "
                           "Landvorrang schützt die Lkw." % (MEHRHEIT, n))
    return "warning", "Nicht erfüllt (Schwelle: mindestens %d von %d Einstellungen) sind: %s." % (MEHRHEIT, n, ", ".join(AUSSAGE[f] for f in fehlt))


def rangfolge_haelt(d) -> tuple:
    """(gilt L < Ä < S für die Lkw-Wartezeit bei Last* in allen Änderungen E1 bis E7 und der Standardanlage, in beiden Betrieben; Zahl der Änderungen)."""
    for b in C.BETRIEBE:
        e = (b, C.EMP_BAUART, C.EMP_FLOTTE)
        for emp in ("",) + tuple(C.EMPFINDLICHKEIT):
            w = {r: m(d, e, lst(e), r, "kran", emp) for r in C.EMP_REGELN}
            if not w["L"] < w["A"] < w["S"]:
                return False, len(C.EMPFINDLICHKEIT)
    return True, len(C.EMPFINDLICHKEIT)


# ------------------------------------------------------------------ was die Messung nicht getragen hat (steht auf der Seite und in der README, Wort für Wort)

def verfehlt(d) -> list:
    """Die Aussagen, die vor der Messung erwartet waren und sie nicht bestanden haben: (Kürzel, Erwartung, Befund)."""
    n = len(EINST)
    r6, r7, r8, r9, r10, r11 = f6(d), f7(d), f8(d), f9(d), f10(d), f11(d)
    r8s = f8_schiff_vor_land(d)
    laden_lo, laden_hi = streuung_f10(d, "laden")
    loe_lo, loe_hi = streuung_f10(d, "loeschen")
    drin = [wann for wann, lo, hi in (("beim Laden", laden_lo, laden_hi), ("beim Löschen", loe_lo, loe_hi)) if lo <= 10 <= hi]        # Intervalle, die die Schwelle enthalten
    wo = "in beiden Betrieben" if len(drin) == 2 else "".join(drin)
    g_abstand = {r: [z[r][0] for z in r6["je"].values()] for r in ("G½", "G2")}
    g_lkw = {r: [100 * z[r][1] for z in r6["je"].values()] for r in ("G½", "G2")}
    unterschied = [g0 - gl for g0, gl in r9["je"].values()]
    return [
        ("F6", "Eine Mischregel ist ein Kompromiss: höchstens 1 Pp weniger Umschlag als „%s“ und höchstens halb so lange Lkw-Wartezeit." % C.REGEL_NAME["S"],
         "In %d von %d Einstellungen erfüllt keine der beiden Mischregeln beides. Der Abstand zu „%s“ beträgt bei „%s“ %s Pp, bei „%s“ %s Pp; die Lkw-Wartezeit liegt bei %s %% "
         "bzw. %s %% der von „%s“." % (n - r6["ok"], n, C.REGEL_NAME["S"], C.REGEL_NAME["G½"], _spanne(g_abstand["G½"]), C.REGEL_NAME["G2"], _spanne(g_abstand["G2"]),
                                      _spanne(g_lkw["G½"], 0), _spanne(g_lkw["G2"], 0), C.REGEL_NAME["S"])),
        ("F7", "Ein Vorrang verlagert die Wartezeit nur, er spart keine: Die arbeitsgewichtete Kranwartezeit unterscheidet sich zwischen „%s“ und „%s“ um höchstens 10 %%."
         % (C.REGEL_NAME["S"], C.REGEL_NAME["L"]),
         "In %d von %d Einstellungen unterscheidet sie sich um mehr; bei „%s“ ist sie in %d von %d kleiner als bei „%s“ (%s s gegen %s s)."
         % (n - r7["n_klein"], n, C.REGEL_NAME["L"], r7["l_kleiner"], n, C.REGEL_NAME["S"], _spanne([l for _, l in r7["c"]], 0), _spanne([s for s, _ in r7["c"]], 0))),
        ("F8", "Überlast hat ein Knie: Bei Last 8 ist die Lkw-Wartezeit mindestens das Dreifache der bei Last*.",
         "In %d von %d Einstellungen; das Verhältnis liegt zwischen %s und %s (bei „%s“, Wartezeit auf den Kran). Bei „%s“ ist die Verweilzeit bei Last 8 das %s- bis %s-fache der bei Last* "
         "(mindestens das Dreifache in %d von %d), die Wartezeit auf den Kran das %s- bis %s-fache: Das Dreifache erreicht dort nur die Verweilzeit, nicht die Wartezeit auf den Kran (die Verweilzeit ist bei Überlast zum Teil an die Lauflänge gebunden)."
         % (r8["n"], n, K(min(r8["verhaeltnis"])), K(max(r8["verhaeltnis"])), C.REGEL_NAME["A"], C.REGEL_NAME["S"], K(min(r8s["verweil"])), K(max(r8s["verweil"])),
            r8s["n_verweil"], n, K(min(r8s["kran"])), K(max(r8s["kran"])))),
        ("F9", "Die Fahrzeugfrage verschiebt sich: Der Gewinn von 6 gegen 3 Fahrzeuge je Brücke ist bei Last* um mindestens 1 Pp kleiner als ohne Landlast.",
         "In %d von %d Kombinationen aus Betrieb und Bauart; der Unterschied (ohne Landlast minus Last*) liegt zwischen %s und %s Pp." % (r9["n"], len(r9["je"]), ev.vorzeichen(min(unterschied)), ev.vorzeichen(max(unterschied)))),
        ("F10a", "Ein Spitzenprofil der Ankünfte verlängert die Lkw-Wartezeit bei „%s“ um mindestens 10 %%." % C.REGEL_NAME["A"],
         "Es verlängert sie beim Laden um %s %% und beim Löschen um %s %% (Bootstrap-Intervall, 95 %%, über die Zufalls-Seeds: Laden %s bis %s %%, Löschen %s bis %s %%)%s"
         % (K(r10["mehr"]["laden"]), K(r10["mehr"]["loeschen"]), K(laden_lo), K(laden_hi), K(loe_lo), K(loe_hi),
            "; die Schwelle von 10 %% liegt %s innerhalb der Streuung." % wo if drin else ".")),
        ("Schranke", "Kein Lauf dauert länger als 36 Stunden.",
         "Der längste Lauf dauert %s h. Die Schranke ist auf %d h angehoben (kein Lauf erreicht sie); sie war nur eine Annahme zum Erkennen eines Stillstands." % (K(r11["laengster"]), C.LAUFLAENGE_H)),
    ]


# ------------------------------------------------------------------ der eine Lauf und das Paar A gegen B

def _kran_satz(name_a, ka, name_b=None, kb=None) -> str:
    """Satz über die Wartezeit der Lkw auf den Stapelkran (leer, wenn es bei Last 0 keine Lkw gibt)."""
    if ka is None:
        return ""
    if name_b is None or kb is None:
        return " Die Lkw warten im Mittel %s s auf den Stapelkran." % ev.tausend(ka, 0)
    return " Die Lkw warten im Mittel %s s bei „%s“ und %s s bei „%s“ auf den Stapelkran." % (ev.tausend(ka, 0), name_a, ev.tausend(kb, 0), name_b)


def verdict_einzel(name_a: str, a, name_b: str | None, b):
    """Satz zu dem einen Lauf der Seite; `a`, `b`: Lauf mit `verklemmt`, `stand_ms`, `werte` (ganz, kran)."""
    for lauf, name in ((a, name_a), (b, name_b)):
        if lauf is not None and lauf.verklemmt:
            return "error", "„%s“ ist in diesem Lauf verklemmt: Nach %s h geschieht nichts mehr, obwohl noch Aufträge offen sind." % (name, K(lauf.stand_ms / 3_600_000))
    if b is None:
        return "info", "In diesem einen Lauf schafft „%s“ %s Container je Brückenstunde.%s Ein Lauf ist kein Mittel." % (name_a, K(a.werte["ganz"]), _kran_satz(name_a, a.werte["kran"]))
    diff = a.werte["ganz"] - b.werte["ganz"]
    if abs(diff) < 0.05:
        kern = "liegen „%s“ und „%s“ im Umschlag gleichauf" % (name_a, name_b)
    else:
        vorn, hinten = (name_a, name_b) if diff > 0 else (name_b, name_a)
        kern = "schafft „%s“ %s Container je Brückenstunde mehr als „%s“" % (vorn, K(abs(diff)), hinten)
    return "info", "In diesem einen Lauf %s (dieselben Lkw-Ankünfte, dieselben Container und Dauern).%s Ein Lauf ist kein Mittel." % (
        kern, _kran_satz(name_a, a.werte["kran"], name_b, b.werte["kran"]))


def verdict_paar(name_a: str, name_b: str, ua: list, ub: list, ka: list | None = None, kb: list | None = None):
    """Mittel über die vorgerechneten Zufalls-Seeds: Umschlag `ua`, `ub`, Lkw-Wartezeit `ka`, `kb` (None: keine Lkw)."""
    n = len(ua)
    kopf = "Im Mittel über %d Zufalls-Seeds: " % n
    sk = _kran_satz(name_a, None if ka is None else ev.mittel(ka), name_b, None if kb is None else ev.mittel(kb))
    v = ev.differenz(ua, ub)
    if v.mittel == 0 and v.se == 0:
        return "info", kopf + "„%s“ und „%s“ ergeben in allen Läufen denselben Umschlag.%s" % (name_a, name_b, sk)
    zahl = "%s %% gegenüber „%s“ (Standardfehler %s Prozentpunkte)" % (ev.vorzeichen(v.prozent), name_b, K(100 * v.se / ev.mittel(ub)))
    deutlich = abs(v.prozent) >= C.DEUTLICH_PROZENT and abs(v.mittel) >= C.DEUTLICH_SE * v.se
    if not deutlich:
        return "info", kopf + "zwischen „%s“ und „%s“ ist im Umschlag kein deutlicher Unterschied zu erkennen (mindestens %d %% und %d Standardfehler wären nötig, die Prozent bezogen auf den Umschlag von „%s“): „%s“ liegt bei %s.%s" % (
            name_a, name_b, C.DEUTLICH_PROZENT, C.DEUTLICH_SE, name_b, name_a, zahl, sk)
    vorn, hinten = (name_a, name_b) if v.mittel > 0 else (name_b, name_a)
    return ("success" if v.mittel > 0 else "warning"), kopf + "„%s“ liegt im Umschlag deutlich vor „%s“; „%s“ liegt bei %s.%s" % (vorn, hinten, name_a, zahl, sk)
