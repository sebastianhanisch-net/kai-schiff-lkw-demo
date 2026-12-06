"""Rechnet die Werte der Experimente vor und schreibt precomputed.json (mit Wiederaufnahme: was schon in der Datei steht, wird nicht noch einmal gerechnet).

    python generate_precomputed.py [Prozesse]

Raster: 2 Betriebe (Laden, Löschen) × 3 Bauarten × 2 Fahrzeugzahlen (3 und 6 je Brücke) × (Last 0 mit einer Regel + 3 Lasten × 5 Regeln) = 192 Einstellungen,
dazu die Empfindlichkeit E1 bis E7 (2 Betriebe × 7 Änderungen × 3 Regeln = 42, nur Rahmen, 6 Fahrzeuge, Last*): 234 Einstellungen; je Einstellung 50 Zufalls-Seeds
(8000 bis 8049), zusammen 11 700 Läufe. Jeder Lauf wird mit Protokoll gerechnet und vom Protokollprüfer mit den Landsätzen geprüft (Funde stehen in der Datei).
"""

import itertools
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import slk_constants as C
import slk_evaluation as ev


def auftraege() -> list:
    """(Betrieb, Bauart, Fahrzeuge je Brücke, Last, Regel, Empfindlichkeit)."""
    aus = []
    for betrieb, bauart, fz in itertools.product(C.BETRIEBE, C.BAUARTEN, C.FLOTTEN):
        aus.append((betrieb, bauart, fz, 0, "A", ""))
        aus += [(betrieb, bauart, fz, last, regel, "") for last in C.LASTEN[1:] for regel in C.REGELN]
    for betrieb, emp, regel in itertools.product(C.BETRIEBE, C.EMPFINDLICHKEIT, C.EMP_REGELN):
        aus.append((betrieb, C.EMP_BAUART, C.EMP_FLOTTE, C.LASTSTERN[betrieb], regel, emp))
    return aus


def land_fuer(last: int, emp: str):
    """Die Landseite einer Einstellung: Standard, bei E1 bis E7 mit der einen Änderung."""
    from ts_land import Land
    return Land(last=float(last), **C.EMPFINDLICHKEIT.get(emp, {}))


def rechne(auftrag, seeds=C.MESS_SEEDS) -> dict:
    betrieb, bauart, fz, last, regel, emp = auftrag
    a = ev.anlage(betrieb, bauart, fz)
    aus = {f: [] for f in ev.ALLE_FELDER}
    fehler = []
    for seed in seeds:
        try:
            lauf = ev.einzellauf(a, land_fuer(last, emp), regel, seed, pruefen=True)
        except Exception as e:                         # ein Fehler ist ein Befund, kein Messwert
            fehler.append("%d: %r" % (seed, e))
            lauf = None
        if lauf is None:
            werte = {f: None for f in ev.ALLE_FELDER}
            werte["status"] = ev.STATUS_FEHLER
        elif lauf.verklemmt:
            werte = {f: None for f in ev.ALLE_FELDER}
            werte.update(status=ev.STATUS_VERKLEMMT, funde=lauf.funde, dauer_h=lauf.stand_ms / 3_600_000)
        else:
            werte = lauf.werte
        for f in ev.ALLE_FELDER:
            aus[f].append(werte[f])
    stellen = {name: s for name, (_, s) in ev.FELDER.items()}
    stellen.update(dauer_h=None, funde=None, status=None, **{p + z: 3 for p in ("ms_", "ml_") for z in ev.MATRIX_ZUSTAENDE})
    zelle = {f: [None if x is None else (x if stellen[f] is None else round(x, stellen[f])) for x in aus[f]] for f in ev.ALLE_FELDER}
    zelle["fehler"] = fehler
    return zelle


def main(prozesse: int):
    daten = {"seeds": list(C.MESS_SEEDS), "zellen": {}}
    if ev.PRECOMPUTED.exists():
        daten = ev.lade_precomputed()
    alle = [a for a in auftraege() if ev.schluessel(*a) not in daten["zellen"]]
    print("%d Einstellungen zu rechnen" % len(alle), flush=True)
    t0 = time.perf_counter()

    def speichern():
        daten["zellen"] = {k: daten["zellen"][k] for k in sorted(daten["zellen"])}
        ev.PRECOMPUTED.write_bytes((json.dumps(daten, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8"))

    with ProcessPoolExecutor(max_workers=prozesse) as pool:
        for i, (auftrag, ergebnis) in enumerate(zip(alle, pool.map(rechne, alle)), 1):
            daten["zellen"][ev.schluessel(*auftrag)] = ergebnis
            if i % 10 == 0:
                speichern()
                print("%d von %d Einstellungen, %.0f s" % (i, len(alle), time.perf_counter() - t0), flush=True)
    speichern()
    print("fertig: %d Läufe, %.0f s" % (len(alle) * len(C.MESS_SEEDS), time.perf_counter() - t0), flush=True)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 12)
