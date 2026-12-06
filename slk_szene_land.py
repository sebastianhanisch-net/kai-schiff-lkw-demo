"""Draufsicht mit Landseite: erweitert die Szene des Kerns (`tk_szene`) um die Lkw, ohne die Kernquelle zu ändern.

`tk_szene` kennt die Sätze der Landseite (lkw_an, lkw_platz, land_a, land_t1, land_e, land_weg, land_wahl) nicht. Hier liest eine Unterklasse des Bauers sie mit,
die Kranaufträge der Lkw erscheinen als Kranphasen (Pseudo-Brücke = n_bruecken, Container = Lkw-Nummer), die Lkw als Belegung der Landplätze je Block und als Schlange vor
den Landplätzen. Die Seite dazu ist die Vorlage des Kerns, an wenigen Stellen ergänzt (jede Ersetzung wird auf genau einen Treffer geprüft; ändert sich die Vorlage,
bricht der Import, nicht die Darstellung). Wie im Kern rechnet die Szene nichts nach, sie ordnet das Protokoll nur um.

Neue Felder der Szene: `land` ({bay, plaetze}), `plaetze_l` (je Block, je Landplatz: [t0, t1, s, abholung, Lkw-Nummer, 0] mit s = 1 wartet auf den Kran, 2 wird bedient)
und `schlange` (je Block: [t0, t1] je Lkw, der auf einen Landplatz wartet).
"""

import json

import tk_anlage as an
import tk_szene as ts


class LandBauer(ts.Bauer):
    """Der Bauer des Kerns, der zusätzlich die Landsätze liest."""

    def __init__(self, kopf: dict):
        super().__init__(kopf)
        self.land = kopf.get("land")
        n = self.land["plaetze"] if self.land else 0
        self.l_platz = [ts.Plaetze(n) for _ in range(self.ny)]
        self.lkw = {}                                        # Lkw-Nummer → (Block, abholung, bay, reihe, lage)
        self.warten = {}                                     # Lkw-Nummer → (Block, Ankunft), solange er auf einen Landplatz wartet
        self.schlange = [[] for _ in range(self.ny)]         # je Block: (Ankunft, Platz)
        self.land_beginn = {}                                # Block → (Beginn, Lkw-Nummer, Kranstand)
        self.land_t1 = {}                                    # Lkw-Nummer → Ende von Teil 1

    # ------------------------------------------------------------------ Lkw
    def s_lkw_an(self, t, j, n, art, bay, reihe, lage):
        self.lkw[n] = (j, art == "abholung", bay, reihe, lage)
        self.warten[n] = (j, t)

    def s_lkw_platz(self, t, j, n):
        _, a = self.warten.pop(n)
        self.schlange[j].append((a, t))
        self.l_platz[j].neu(t, ("l", n), 1, int(self.lkw[n][1]), n, 0)

    def s_land_a(self, t, j, n, bay, reihe):
        c = self.kran[j]
        assert (bay, reihe) == c.pos, "Kran %d steht anders als das Protokoll sagt" % j
        c.phase(c.frei_seit, t, c.frei_code, c.pos, c.pos)
        c.auftrag = (t, self.nb, n, c.pos)
        c.marke = t
        self.l_platz[j].zustand(("l", n), t, 2)

    def s_land_t1(self, t, j, n):
        self.land_t1[n] = t

    def s_land_e(self, t, j, n):
        """Die Phasen des Auftrags aus den Zeiten des Protokolls und den Formeln des Kerns (wie `s_kran_zone` und `s_kran_e` es für Schiffsaufträge tun)."""
        c = self.kran[j]
        t0, _, _, pos0 = c.auftrag
        t1 = self.land_t1[n]
        _, abholung, bay, reihe, lage = self.lkw[n]
        zone, ort, nb = (self.land["bay"], 0), (bay, reihe), self.nb
        if abholung:
            if not self.k["kranzeit_null"]:
                a = min(t1, t0 + an.kran_fahrt(pos0, ort))
                b = min(t1, a + an.greifzeit(an.stapelhoehe(lage)))
                c.phase(t0, a, 2, pos0, ort, nb, n)
                c.phase(a, b, 3, ort, ort, nb, n)
                c.phase(b, t1, 4, ort, zone, nb, n)
                c.phase(t1, t, 6, zone, zone, nb, n)
            c.pos = zone
        else:
            if not self.k["kranzeit_null"]:
                a = min(t1, t0 + an.kran_fahrt(pos0, zone))
                c.phase(t0, a, 2, pos0, zone, nb, n)
                c.phase(a, t1, 3, zone, zone, nb, n)
                b = min(t, t1 + an.kran_fahrt(zone, ort))
                c.phase(t1, b, 4, zone, ort, nb, n)
                c.phase(b, t, 6, ort, ort, nb, n)
            c.pos = ort
        c.auftrag = None
        c.frei_seit, c.frei_code = t, 1 if c.offen else 0

    def s_land_weg(self, t, j, n):
        self.l_platz[j].frei(("l", n), t)

    def s_land_wahl(self, t, j, wahl, wahlbar):
        pass

    def schliesse(self, t: int):
        super().schliesse(t)
        for gruppe in self.l_platz:
            gruppe.schliesse(t)
        for n, (j, a) in self.warten.items():
            self.schlange[j].append((a, t))


def szene(kopf: dict, saetze, von: int = None, dauer_s: int = ts.FENSTER_S, vorlauf: int = 100) -> dict:
    """Szene des Zeitfensters [von, von + dauer_s] wie `tk_szene.szene`, dazu die Landseite (nur wenn der Lauf Lkw hat)."""
    if von is None:
        von = ts.fensterbeginn(saetze, kopf["n_bruecken"], vorlauf)
    ende_lauf = saetze[-1][1] if saetze else 0
    bis = min(von + dauer_s * 1000, ende_lauf)
    if bis <= von:
        von, bis = 0, max(1, min(dauer_s * 1000, ende_lauf))
    bauer = LandBauer(kopf)
    bauer.lies(saetze)
    bauer.schliesse(max(ende_lauf, bis))
    nb, ny = bauer.nb, bauer.ny
    s = {
        "anlage": {"n_bruecken": nb, "n_bloecke": ny, "bruecken_x": list(an.BRUECKEN_X[:nb]), "block_x": [20 + 40 * j for j in range(ny)],
                   "block_y": an.BLOCK_Y, "n_bay": an.N_BAY, "bay_m": an.BAY_M, "n_reihe": an.N_REIHE,
                   "p": kopf["plaetze_bruecke"], "z": kopf["plaetze_block"]},
        "kopf": {"betrieb": kopf["betrieb"], "variante": kopf["variante"], "n_fahrzeuge": kopf["n_fahrzeuge"]},
        "von_s": ts._s(ts.zehntel(von)),
        "dauer": ts._s(ts.zehntel(bis - von)),
        "fertig": [[ts._s(ts.zehntel(t - von)) for t in zeiten if von < t <= bis] for zeiten in bauer.fertig],
        "bruecke": [ts._fenster(x, von, bis) for x in bauer.bruecke],
        "fz": [ts._fahrten(f.abschnitte, von, bis) for f in bauer.fz],
        "asc": [ts._kranphasen(c.phasen, von, bis) for c in bauer.kran],
        "plaetze_k": [[ts._fenster(platz, von, bis) for platz in gruppe.liste] for gruppe in bauer.k_platz],
        "plaetze_b": [[ts._fenster(platz, von, bis) for platz in gruppe.liste] for gruppe in bauer.b_platz],
    }
    if bauer.land and bauer.lkw:                         # ohne Lkw (Last 0) bleibt es die Szene des Kerns
        s["land"] = {"bay": bauer.land["bay"], "plaetze": bauer.land["plaetze"]}
        s["plaetze_l"] = [[ts._fenster(platz, von, bis) for platz in gruppe.liste] for gruppe in bauer.l_platz]
        s["schlange"] = [ts._fenster(liste, von, bis) for liste in bauer.schlange]
    return s


# ------------------------------------------------------------------ die Seite: Vorlage des Kerns mit Ergänzungen

def _ersetze(text: str, alt: str, neu: str) -> str:
    assert text.count(alt) == 1, "Stelle der Vorlage nicht eindeutig oder nicht mehr da: %r" % alt[:60]
    return text.replace(alt, neu)


def _vorlage() -> str:
    v = ts.VORLAGE.read_text(encoding="utf-8")
    v = _ersetze(v, "<title>Draufsicht der Seeseite</title>", "<title>Draufsicht der Anlage mit Landseite</title>")
    # Erklärtext der Legende
    v = _ersetze(v, '<p class="klein">Quer ist die Zeichnung', '<p class="klein">Landseite: Unter dem Ende jedes Blocks (bei der Landzone am Schiffsende: am Blockkopf unter den '
                 'Übergabeplätzen) liegen die Landplätze der Lkw. Ein Lkw, der auf einen Platz wartet, steht in der Schlange (nur als Zahl). Auf dem Platz wartet er auf den '
                 'Stapelkran (orange, schraffiert) oder wird bedient (grün). Der Stapelkran ist türkis, solange er einen Lkw bedient. Land und See teilen nur den Stapelkran; '
                 'die Fahrzeuge der Seeseite sind davon nur über die Wartezeit am Kran betroffen. Die Regel sagt, welcher Auftrag als Nächster drankommt; unterbrochen wird nie.</p>\n'
                 '    <p class="klein">Quer ist die Zeichnung')
    # Höhe: unter den Blöcken ist Platz für die Landplätze
    v = _ersetze(v, "return Math.round(w * bildY(Y1) / (weltRechts(sz) - X0)) + BODEN_PX;",
                 "return Math.round(w * bildY(Y1) / (weltRechts(sz) - X0)) + BODEN_PX + (sz.land ? 44 : 0);")
    # Auswertung: Belegung der Landplätze und Schlange
    v = _ersetze(v, "    z.pb = plaetze(sz.plaetze_b);\n",
                 "    z.pb = plaetze(sz.plaetze_b);\n"
                 "    z.pl = sz.plaetze_l ? plaetze(sz.plaetze_l) : [];\n"
                 "    z.lq = (sz.schlange || []).map(function (liste) {\n"
                 "      var n = 0;\n"
                 "      for (var q = 0; q < liste.length; q++) { if (liste[q][0] <= t && t < liste[q][1]) { n++; } }\n"
                 "      return n;\n"
                 "    });\n")
    # Farben
    v = _ersetze(v, 'asc: "#c9a2ff", chipText: "#0b1220"', 'asc: "#c9a2ff", land: "#4fd1c5", chipText: "#0b1220"')
    v = _ersetze(v, 'asc: "#6f42c1", chipText: "#ffffff"', 'asc: "#6f42c1", land: "#0e7c78", chipText: "#ffffff"')
    # Zeichnen: Landplätze vor den Brücken
    v = _ersetze(v, "    // Brücken\n    for (b = 0; b < nb; b++) {\n", """    // Landseite: Landplätze der Lkw an jedem Block und ihre Schlange  (JavaScript-Quelltext; lint-ok: ascii-umlaut, dezimalpunkt)
    if (sz.land) {
      for (j = 0; j < ny; j++) {
        var lx = an.block_x[j], ln = sz.land.plaetze;
        var ly0 = an.block_y + (an.n_bay + 0.5) * an.bay_m;
        var ay = sz.land.bay > an.n_bay / 2 ? Y(ly0) + 34 : Y(an.block_y + 0.5 * an.bay_m) + 30;
        var lb = Math.max(9, 5.2 * sc), lh = Math.max(12, 8 * sc);
        for (i = 0; i < ln; i++) {
          var lcx = X(lx + (i - (ln - 1) / 2) * 7);
          var lk = z.pl[j] ? z.pl[j][i] : null;
          ctx.strokeStyle = pal.land;
          ctx.lineWidth = 1;
          ctx.strokeRect(lcx - lb / 2 - 1.5, ay - lh / 2 - 1.5, lb + 3, lh + 3);
          if (lk) {
            ctx.fillStyle = lk.s === 2 ? pal.uebergabe : pal.wartet;
            ctx.fillRect(lcx - lb / 2, ay - lh / 2, lb, lh);
            if (lk.s === 1) { schraffur(ctx, lcx - lb / 2, ay - lh / 2, lb, lh, pal.wartetLinie, 4); }
            ctx.fillStyle = pal.text;
            ctx.fillRect(lcx - lb / 2, ay - lh / 2, lb, Math.max(3, lh * 0.25));
            if (lk.v === 0) { behaelter(ctx, lcx, ay + lh * 0.12, lb * 0.8, lh * 0.45, pal, false); }
          }
        }
        var wq = z.lq[j] || 0;
        ctx.fillStyle = pal.land;
        ctx.textAlign = "center";
        ctx.fillText(wq > 0 ? "Lkw: " + wq + " warten" : "Land", X(lx), ay + lh / 2 + 12);
      }
    }

    // Brücken
    for (b = 0; b < nb; b++) {
""")
    # Kran bei Landaufträgen türkis
    v = _ersetze(v, "      var af = e.code === 0 ? pal.frei : warte ? pal.wartet : pal.asc;",
                 "      var istLand = e.b >= nb && e.code >= 2;\n      var af = e.code === 0 ? pal.frei : warte ? pal.wartet : istLand ? pal.land : pal.asc;")
    # Text für Screenreader und Zeile unter dem Titel
    v = _ersetze(v, 'return "Im Ausschnitt fertig: " + fertig + "." + (warte ? " Brücken haben bisher " + warte + " der Zeit gewartet." : "");',
                 'var lkwText = "";\n'
                 '    if (z.pl && z.pl.length) {\n'
                 '      var auf = 0, anst = 0;\n'
                 '      z.pl.forEach(function (g) { g.forEach(function (s) { if (s) { auf++; } }); });\n'
                 '      z.lq.forEach(function (n) { anst += n; });\n'
                 '      lkwText = " Lkw auf Landplätzen: " + auf + ", vor den Landplätzen wartend: " + anst + ".";\n'
                 '    }\n'
                 '    return "Im Ausschnitt fertig: " + fertig + "." + (warte ? " Brücken haben bisher " + warte + " der Zeit gewartet." : "") + lkwText;')
    # Legende
    v = _ersetze(v, '["asc-frei", "Stapelkran ohne Auftrag"]\n', '["asc-frei", "Stapelkran ohne Auftrag"],\n'
                 '    ["asc-land", "Stapelkran bedient einen Lkw (türkis)"], ["lkw-wartet", "Lkw wartet auf dem Landplatz auf den Kran"],\n'
                 '    ["lkw-bedient", "Lkw wird bedient (grün)"]\n')
    v = _ersetze(v, '      case "asc-frei": kran(pal.frei); break;\n',
                 '      case "asc-frei": kran(pal.frei); break;\n'
                 '      case "asc-land": kran(pal.land); break;\n'
                 '      case "lkw-wartet": ctx.fillStyle = pal.wartet; ctx.fillRect(cx - 5, cy - 8, 10, 16); schraffur(ctx, cx - 5, cy - 8, 10, 16, pal.wartetLinie, 4); break;\n'
                 '      case "lkw-bedient": ctx.fillStyle = pal.uebergabe; ctx.fillRect(cx - 5, cy - 8, 10, 16); break;\n')    # lint-ok: ascii-umlaut (Schlüssel der Palette des Kerns)
    return v


VORLAGE = _vorlage()


def seite(felder: list, dunkel: bool = False) -> str:
    """HTML der Draufsicht mit Landseite. `felder`: Liste von (Titel, Szene), höchstens zwei. Nur selbst erzeugte Daten übergeben (kein Escaping von HTML-Quellen)."""
    daten = {"dunkel": bool(dunkel), "felder": [{"titel": titel, "szene": s} for titel, s in felder]}
    text = json.dumps(daten, separators=(",", ":"), ensure_ascii=False).replace("<", "\\u003c")      # „<“ als JSON-Escape: kein Text beendet den Datenblock
    return VORLAGE.replace("__DATEN__", text)
