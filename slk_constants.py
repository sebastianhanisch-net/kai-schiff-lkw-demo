"""Konstanten: Reglerwerte, feste Anlage, Raster der vorgerechneten Werte, Messung und Presets."""

import tk_anlage as an

# Feste Anlage (nur für sie gilt die Messung)
N_BRUECKEN, N_BLOECKE, N_CONTAINER = 3, 6, 500
PLAETZE, FENSTER = 4, 4                                # Übergabeplätze je Block, Auftragsfenster (fest)

BETRIEBE = (an.LADEN, an.LOESCHEN)
BETRIEB_NAME = {an.LADEN: "Laden", an.LOESCHEN: "Löschen"}
BAUARTEN = (an.RAHMEN, an.ATT, an.STRADDLE)
BAUART_NAME = {an.RAHMEN: "ATT mit Übergaberahmen", an.ATT: "ATT ohne Rahmen", an.STRADDLE: "Straddle Carrier"}
BAUART_KURZ = {an.RAHMEN: "Rahmen", an.ATT: "ATT", an.STRADDLE: "Straddle"}
FLOTTEN = (3, 6)                                       # Fahrzeuge je Brücke (nur die gemessenen)
LASTEN = (0, 2, 4, 8)                                  # Lkw je Stunde und Block
LASTSTERN = {an.LADEN: 4, an.LOESCHEN: 2}              # Last*: Laden 4, Löschen 2

# Vorrangregeln: die Kürzel sind die des Bausteins (ts_land.REGELN)
REGELN = ("S", "G½", "A", "G2", "L")
REGEL_NAME = {"S": "Schiff vor Land", "G½": "Mischung schiffsnah (G½)", "A": "Älteste zuerst", "G2": "Mischung landnah (G2)", "L": "Land vor Schiff"}
REGEL_KURZ = {"S": "S", "G½": "G½", "A": "Ä", "G2": "G2", "L": "L"}          # „Ä“ im Text für „älteste zuerst“
REGEL_FARBE = {"S": "#1f6feb", "G½": "#7aa7e8", "A": "#8a8f98", "G2": "#e0a46a", "L": "#c4652f"}
# Adresszeile: ein Kürzel ohne Sonderzeichen je Regel
REGEL_URL = {"S": "S", "G½": "GS", "A": "A", "G2": "GL", "L": "L"}
URL_REGEL = {v: k for k, v in REGEL_URL.items()}

# Landseite (Annahmen ohne Beleg; ihre Wirkung zeigt Experiment 5)
LANDPLAETZE = (1, 2, 4)
ZONE_NAME = {41: "abgewandt (bay 41, am anderen Blockende)", 0: "am Schiffsende (bay 0)"}
ZONEN = (41, 0)
ARTEN = ("gemischt", "anlieferung", "abholung")
ART_NAME = {"gemischt": "Abholung und Anlieferung je zur Hälfte", "anlieferung": "nur Anlieferung", "abholung": "nur Abholung"}
ART_ABHOLUNG = {"gemischt": 0.5, "anlieferung": 0.0, "abholung": 1.0}
POSITIONIEREN_MS = 30_000
SPITZE = ((0.0, 0.75), (4.0, 2.25), (6.0, 0.75))        # Ankunftsprofil von E7: Stufen (Beginn in Stunden, Faktor)

# Empfindlichkeit: je eine Änderung gegen den Standard (Land-Felder des Bausteins), nur Rahmen, 6 Fahrzeuge, Last*, Regeln S, Ä, L
EMPFINDLICHKEIT = {
    "E1": {"plaetze": 1},
    "E2": {"plaetze": 2},
    "E3": {"positionieren_ms": 10_000},
    "E4": {"abholung": 0.0},
    "E5": {"abholung": 1.0},
    "E6": {"bay": 0},
    "E7": {"profil": SPITZE},
}
EMP_NAME = {"": "Standard", "E1": "ein Landplatz je Block", "E2": "zwei Landplätze je Block", "E3": "Positionieren 10 s statt 30 s",
            "E4": "nur Anlieferung", "E5": "nur Abholung", "E6": "Landzone am Schiffsende (bay 0)", "E7": "Spitzenprofil der Ankünfte"}
EMP_REGELN = ("S", "A", "L")
EMP_BAUART, EMP_FLOTTE = an.RAHMEN, 6

# Messung
MESS_SEEDS = tuple(range(8000, 8050))
SEED_MAX, DEFAULT_SEED = 999999, 201
DEUTLICH_PROZENT, DEUTLICH_SE = 2.0, 2.0               # „deutlich“ (F1): Differenz mindestens 2 % von U0 und mindestens 2 Standardfehler
LAUFLAENGE_H = 100                                     # Schranke der Lauflänge (F11); in der Vormessung von 36 h auf 100 h geändert
SZENE_AB_H = 4                                         # die Draufsicht beginnt zu diesem Zeitpunkt
SZENE_DAUER_S = 600                                    # und zeigt diese Zeitspanne
FARBE_GRENZE = "#7f7f7f"

# Presets: Werte wie die Regler; fehlende Regler bedeuten Standard (Zahlen in den Hilfetexten: Mittel über 50 Zufalls-Seeds, tests/test_claims.py)
PRESETS = {
    "Land gegen Schiff": {},
    "Überlast": {"last": 8, "regel_a": "A", "regel_b": "S"},
    "Ein Landplatz": {"plaetze": 1},
    "Nur Anlieferung": {"art": "anlieferung", "regel_a": "A", "regel_b": "S"},
    "Löschen": {"betrieb": an.LOESCHEN, "last": 2},
}
PRESET_HELP = {
    "Land gegen Schiff": "Der Standard: Laden mit ATT und Übergaberahmen, 6 Fahrzeuge je Brücke, 4 Lkw je Stunde und Block. A gibt dem Lkw Vorrang am Stapelkran, B dem Schiff.",
    "Überlast": "8 Lkw je Stunde und Block, beim Laden doppelt so viel wie Last*, beim Löschen das Vierfache; A: älteste zuerst, B: Schiff vor Land.",
    "Ein Landplatz": "Nur ein Landplatz je Block statt vier (Annahme E1 der Empfindlichkeit); sonst der Standard.",
    "Nur Anlieferung": "Alle Lkw liefern an, keiner holt ab (Annahme E4 der Empfindlichkeit); A: älteste zuerst, B: Schiff vor Land.",
    "Löschen": "Das Schiff wird gelöscht statt geladen; Last* des Löschens: 2 Lkw je Stunde und Block.",
}
