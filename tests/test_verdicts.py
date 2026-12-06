"""Urteils-Texte an handgesetzten Werten: Schwellen, Art und jede Zahl im Text."""

from types import SimpleNamespace

import slk_constants as C
import slk_urteile as u


def lauf(ganz, kran=None, verklemmt=False, stand_ms=0):
    return SimpleNamespace(verklemmt=verklemmt, stand_ms=stand_ms, werte=None if verklemmt else {"ganz": ganz, "kran": kran})


def test_einzel():
    art, text = u.verdict_einzel("X", lauf(23.0, 120.0), None, None)
    assert art == "info" and "schafft „X“ 23,0 Container je Brückenstunde. Die Lkw warten im Mittel 120 s auf den Stapelkran. Ein Lauf ist kein Mittel." in text
    assert "Lkw" not in u.verdict_einzel("X", lauf(23.0), None, None)[1].split("Ein Lauf")[0].replace("Container", "")      # ohne Lkw kein Satz über sie
    text = u.verdict_einzel("X", lauf(21.0, 500.0), "Y", lauf(22.5, 90.0))[1]
    assert "schafft „Y“ 1,5 Container je Brückenstunde mehr als „X“" in text and "500 s bei „X“ und 90 s bei „Y“" in text
    assert "gleichauf" in u.verdict_einzel("X", lauf(22.01), "Y", lauf(22.0))[1]
    art, text = u.verdict_einzel("X", lauf(0, verklemmt=True, stand_ms=9_000_000), "Y", lauf(22.0))
    assert art == "error" and "„X“ ist in diesem Lauf verklemmt: Nach 2,5 h" in text
    assert u.verdict_einzel("X", lauf(22.0), "Y", lauf(0, verklemmt=True, stand_ms=3_600_000))[0] == "error"


def test_paar():
    gleich = [30.0] * 4
    art, text = u.verdict_paar("X", "Y", [31.0, 32.0, 31.0, 32.0], gleich)
    assert art == "success" and "„X“ liegt im Umschlag deutlich vor „Y“; „X“ liegt bei +5,0 % gegenüber „Y“ (Standardfehler 1,0 Prozentpunkte)." in text and "4 Zufalls-Seeds" in text
    art, text = u.verdict_paar("X", "Y", [29.0, 28.0, 29.0, 28.0], gleich, [100.0] * 4, [900.0] * 4)
    assert art == "warning" and "„Y“ liegt im Umschlag deutlich vor „X“; „X“ liegt bei −5,0 %" in text and "100 s bei „X“ und 900 s bei „Y“" in text
    art, text = u.verdict_paar("X", "Y", [30.3, 30.4, 30.3, 30.4], gleich)
    assert art == "info" and "kein deutlicher Unterschied" in text and "mindestens 2 % und 2 Standardfehler" in text
    assert "die Prozent bezogen auf den Umschlag von „Y“" in text          # die 2 % beziehen sich auf B, nicht auf den Umschlag ohne Landlast
    art, text = u.verdict_paar("X", "Y", [34.0, 26.0, 34.0, 26.4], gleich)
    assert art == "info" and "kein deutlicher Unterschied" in text
    art, text = u.verdict_paar("X", "Y", gleich, gleich)
    assert art == "info" and "in allen Läufen denselben Umschlag" in text


def eintrag(betrieb, prozent, deutlich=True):
    return {"e": (betrieb, "RAHMEN", 3), "prozent": prozent, "deutlich": deutlich}


def test_kosten():
    r1 = [eintrag(b, p) for b, ps in (("laden", (16.8, 17.7)), ("loeschen", (5.0, 9.4))) for p in ps for _ in range(3)]
    art, text = u.verdict_kosten(r1)
    assert art == "success" and "in 12 von 12 Einstellungen deutlich Umschlag" in text and "beim Laden 16,8 bis 17,7 %; beim Löschen 5,0 bis 9,4 %" in text
    assert "Laden 4, Löschen 2 Lkw" in text and "mindestens 2 % des Umschlags ohne Landlast und mindestens 2 Standardfehler" in text
    r1[0]["deutlich"] = False
    assert u.verdict_kosten(r1)[0] == "success" and "in 11 von 12" in u.verdict_kosten(r1)[1]          # Schwelle: 9
    for x in r1[:4]:
        x["deutlich"] = False
    art, text = u.verdict_kosten(r1)
    assert art == "info" and "in 8 von 12" in text


def test_zahlt():
    r3 = {"pp": [5.0, 19.0] * 6, "mittel": 12.0, "s_ge_l": 12}
    r4 = {"s": [400.0, 3300.0] * 6, "l": [66.0, 81.0] * 6, "halb": 12}
    art, text = u.verdict_zahlt(r3, r4)
    assert art == "success" and "im Mittel 12,0 Prozentpunkte" in text and "5,0 bis 19,0 Pp" in text and "in 12 von 12 Einstellungen ist er mindestens so hoch" in text
    assert "66 bis 81 s gegen 400 bis 3 300 s" in text and "höchstens halb so lang" in text
    assert u.verdict_zahlt({**r3, "mittel": 0.5}, r4)[0] == "info"
    assert u.verdict_zahlt(r3, {**r4, "halb": 8})[0] == "info"
    assert u.verdict_zahlt({**r3, "s_ge_l": 8}, r4)[0] == "info"


def test_wartet():
    r5 = {"lkw": [0.5, 0.8] * 6, "see": [0.02, 0.19] * 6, "a": 12, "b": 12, "beides": 12}
    art, text = u.verdict_wartet(r5)
    assert art == "success" and "in 12 von 12 Einstellungen mindestens die Hälfte" in text and "(50 bis 80 % der Wartezeit)" in text and "(2 bis 19 %)" in text
    assert u.verdict_wartet({**r5, "beides": 8})[0] == "info"


def test_ueberlast():
    art, text = u.verdict_ueberlast({"verhaeltnis": [1.6, 1.94, 1.7], "n": 0})
    assert art == "info" and "das 1,6- bis 1,9-fache" in text and "in 0 von 3 Einstellungen erreicht" in text
    art, text = u.verdict_ueberlast({"verhaeltnis": [3.5] * 12, "n": 12})
    assert art == "warning" and "In 12 von 12 Einstellungen mindestens das Dreifache" in text


def test_annahmen():
    f10 = {"mehr": {"laden": 9.86, "loeschen": 8.0}}
    art, text = u.verdict_annahmen(f10, True, 7)
    assert art == "success" and "bleibt bei allen 7 Änderungen in beiden Betrieben bestehen" in text and "um 9,9 % beim Laden und 8,0 % beim Löschen" in text
    art, text = u.verdict_annahmen(f10, False, 7)
    assert art == "warning" and "bleibt nicht bei allen 7" in text


def test_alle():
    erf = {"F1": True, "F3": True, "F4": True}
    assert u.verdict_alle(erf, 12)[0] == "success" and "mindestens 9 von 12" in u.verdict_alle(erf, 12)[1]
    art, text = u.verdict_alle({**erf, "F3": False}, 12)
    assert art == "warning" and "Schiffsvorrang schützt die Seeseite" in text and "Landvorrang" not in text


def test_schwellen_der_vormessung():
    assert (u.MEHRHEIT, C.DEUTLICH_PROZENT, C.DEUTLICH_SE, C.LAUFLAENGE_H) == (9, 2.0, 2.0, 100)


def test_verfehlt_nennt_jede_verfehlte_aussage(vorgerechnet):
    k = [x[0] for x in u.verfehlt(vorgerechnet)]
    assert k == ["F6", "F7", "F8", "F9", "F10a", "Schranke"]
    erf = u.erfuellt(vorgerechnet)
    assert not any(erf[x] for x in ("F6", "F7", "F8", "F9", "F10a"))              # was hier steht, ist wirklich verfehlt
    assert all(erf[x] for x in ("F1", "F3", "F4", "F5", "F11", "F2", "F10b"))
