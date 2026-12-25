# Schiff oder Lkw: Wem gehört der Stapelkran? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-kai-schiff-lkw-demo.streamlit.app/)**

Fünftes Stück der Reihe zum Containerterminal, nach [Wie viele Fahrzeuge braucht eine Brücke?](https://sebastianhanisch-kai-entkopplung-demo.streamlit.app/),
[Zählen oder rechnen](https://sebastianhanisch-kai-zuteilung-demo.streamlit.app/), [Vorab auslagern](https://sebastianhanisch-kai-vorab-demo.streamlit.app/) und
[Freiheit in der Ladefolge](https://sebastianhanisch-kai-ladefolge-demo.streamlit.app/).
Am Stapelkran eines Blocks treffen zwei Aufträge zusammen: **Schiffsaufträge** (beim Laden: Container aus dem Stapel zum Übergabeplatz für die Fahrzeuge zur Brücke; beim Löschen:
von dort in den Stapel) und **Lkw-Aufträge** (ein Lkw holt einen Container ab oder liefert einen an). Beide brauchen denselben Kran, und der Kran unterbricht nichts. Die Demo fragt,
was die Landlast den Umschlag am Schiff kostet und wer zahlt, wenn eine Regel entscheidet, wem der Kran als Nächstes gehört.

**Alle Anlagenwerte sind angenommen. Das Modell ist nicht validiert; nichts davon ist an einem Terminal gemessen.** Die Zahlen zeigen, wie sich dieses Modell verhält.

## Warum dieses Problem

In den ersten vier Stücken bediente der Stapelkran nur die Seeseite. Ein Terminal hat aber auch eine Landseite, und beide teilen sich oft denselben Kran. Wer bevorzugt wird, gewinnt, und der
andere zahlt: das Schiff mit Umschlag, der Lkw mit Wartezeit. Dabei bleibt die arbeitsgewichtete Kranwartezeit nicht gleich: Bei „Land vor Schiff“ ist sie kleiner (F7). Die Demo macht sichtbar, wie viel das im Modell bei Last* ist.

## Befunde und Korrekturen gegenüber der Vormessung

Vor dem Bau lag eine Vormessung mit elf festgelegten Aussagen und Schwellen. Die Demo hat alles mit anderen Zufalls-Seeds (8000 bis 8049) neu gerechnet; die Zahlen unten sind nur die
dieser Rechnung. **Bestanden** haben F1 (Landlast kostet Umschlag), F3 (Schiffsvorrang schützt die Seeseite), F4 (Landvorrang schützt die Lkw), F5 („nicht unterbrechend“ bremst auch den
Bevorzugten), F2 (Laden leidet mehr als Löschen, nur bei dem gewählten Lastpaar: Laden 8, Löschen 4), F10 Teil b (die Reihenfolge der Regeln bleibt) und F11 (kein Stillstand). **Nicht bestanden** haben F6, F7, F8, F9 und F10 Teil a (beim Laden knapp: 9,9 % gegen die Schwelle von 10 %); die
Lauflängenschranke von F11 wurde nach der ersten Messung von 36 h auf 100 h angehoben. Das steht auch auf der Seite, damit sie nicht nur die bestandenen Aussagen zeigt.

| Aussage | Erwartung vor der Messung | Messung der Demo |
|---|---|---|
| F6 | Eine Mischregel ist ein Kompromiss: höchstens 1 Pp weniger Umschlag als „Schiff vor Land“ und höchstens halb so lange Lkw-Wartezeit | In 12 von 12 Einstellungen erfüllt keine der beiden Mischregeln beides. Der Abstand zu „Schiff vor Land“ beträgt bei G½ 4,2 bis 10,8 Pp, bei G2 4,9 bis 16,5 Pp; die Lkw-Wartezeit liegt bei 22 bis 50 % bzw. 7 bis 26 % der von „Schiff vor Land“ |
| F7 | Ein Vorrang verlagert die Wartezeit nur: Die arbeitsgewichtete Kranwartezeit unterscheidet sich zwischen S und L um höchstens 10 % | In 12 von 12 Einstellungen unterscheidet sie sich um mehr; bei „Land vor Schiff“ ist sie in 12 von 12 kleiner (126 bis 382 s gegen 202 bis 612 s) |
| F8 | Überlast hat ein Knie: Bei Last 8 ist die Lkw-Wartezeit mindestens das Dreifache der bei Last* | In 0 von 12 Einstellungen; das Verhältnis liegt zwischen 1,6 und 1,9 (bei „Älteste zuerst“, Wartezeit auf den Kran). Bei „Schiff vor Land“ ist die Verweilzeit bei Last 8 das 2,8- bis 5,6-fache der bei Last* (mindestens das Dreifache in 11 von 12), die Wartezeit auf den Kran das 0,6- bis 2,1-fache: Das Dreifache erreicht dort nur die Verweilzeit, nicht die Wartezeit auf den Kran (die Verweilzeit ist bei Überlast zum Teil an die Lauflänge gebunden) |
| F9 | Die Fahrzeugfrage verschiebt sich: Der Gewinn von 6 gegen 3 Fahrzeuge je Brücke ist bei Last* um mindestens 1 Pp kleiner als ohne Landlast | In 0 von 6 Kombinationen aus Betrieb und Bauart; der Unterschied liegt zwischen −4,3 und +0,5 Pp |
| F10a | Ein Spitzenprofil der Ankünfte verlängert die Lkw-Wartezeit bei „Älteste zuerst“ um mindestens 10 % | Es verlängert sie beim Laden um 9,9 % und beim Löschen um 8,0 % (Bootstrap-Intervall, 95 %, über die Zufalls-Seeds: Laden 7,5 bis 12,3 %, Löschen 5,3 bis 11,0 %); die Schwelle von 10 % liegt in beiden Betrieben innerhalb der Streuung |
| Schranke | Kein Lauf dauert länger als 36 Stunden | Der längste Lauf dauert 38,0 h; die Schranke ist auf 100 h angehoben (kein Lauf erreicht sie) |

## Modell

Drei Brücken, sechs Blöcke mit je einem Stapelkran, je Brücke 500 Container, vier Übergabeplätze je Block, ein gemeinsamer Pool von Fahrzeugen (drei je Brücke oder sechs je Brücke),
Laden oder Löschen, drei Bauarten (ATT mit Übergaberahmen, ATT ohne Rahmen, Straddle Carrier). Die Seeseite ist die des ersten Stücks mit dessen Standardwerten.

**Landseite:** Je Block kommen Lkw nach einem Zufallsstrom (zufällige Abstände, Rate: die Last in Lkw je Stunde und Block; 0, 2, 4 oder 8). Jeder Lkw stellt sich an einen der Landplätze
des Blocks (einer, zwei oder vier); ist einer frei, entsteht sein Kranauftrag. **Abholung:** Der Kran holt den Container des Lkw aus dem Stapel, stellt ihn in der Landzone ab, der Lkw positioniert
sich (30 s) und fährt ab. **Anlieferung:** Der Kran nimmt den Container vom Lkw in der Landzone, der Lkw fährt ab, der Kran stapelt den Container ein. Der Container eines Lkw liegt an einer
zufälligen Stelle des Blocks; es wird nicht umgestapelt. Die Landzone liegt am abgewandten Ende des Blocks (Bay 41) oder am Schiffsende (Bay 0).

**Vorrang** (nur wenn ein Schiffs- und ein Lkw-Auftrag zugleich wählbar sind; ein laufender Auftrag wird nie unterbrochen): „Schiff vor Land“ (S), „Land vor Schiff“ (L), „Älteste zuerst“ (Ä),
und zwei Mischungen: **G½** (schiffsnah) nimmt den Lkw, wenn er mehr als doppelt so lange gewartet hat wie der Schiffsauftrag, **G2** (landnah), wenn er mehr als halb so lange gewartet hat; sonst das Schiff. Ohne Landlast (Last 0) ist der Lauf
bitgleich der Kern-Kopie dieser Demo (Kern der Reihe; `tests/test_oracle_kai_schiff_lkw.py`, `tests/test_auswertung.py`); gegen die früheren Stücke selbst ist das nicht geprüft.

**Hauptmaß:** Umschlag je Brückenstunde = 500 Container geteilt durch die Stunden, bis die letzte Brücke fertig ist. Als Obergrenze gilt die **Brückengrenze**: dasselbe Maß, wenn nie eine Brücke
wartet; sie ist im Mittel über die Zufalls-Seeds 39,6 Container je Brückenstunde und hängt nicht von Last, Regel und Bauart ab. **Last\*** ist Laden 4, Löschen 2 Lkw je Stunde und Block.

## Methodik

234 Einstellungen (Betrieb × Bauart × Fahrzeuge je Brücke × Last × Regel, dazu je eine Änderung einer Annahme), je 50 Zufalls-Seeds (8000 bis 8049), zusammen 11 700 Läufe in `precomputed.json`.
Alle Vergleiche sind **gepaart**: Alle Regeln und Lasten einer Einstellung bekommen dieselben Zufalls-Seeds; die Ankünfte der Lkw hängen nur vom Zufalls-Seed, vom Block und von der Last ab, nicht
von der Regel. „Deutlich“ heißt: mindestens 2 % Unterschied und mindestens 2 Standardfehler (die 2 % beziehen sich in F1 auf den Umschlag ohne Landlast, beim Vergleich zweier Regeln auf der Seite auf den Umschlag der zweiten Regel). Jeder Lauf wurde mit Protokoll gerechnet und vom Protokollprüfer mit eigenen Formeln und den Landsätzen (anderer Code, gleicher Urheber)
geprüft. Der Verlust an Umschlag ist 100 · (Ū0 − Ū) / Ū0 aus den Mitteln über die Zufalls-Seeds.

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen sind Mittel über 50 Zufalls-Seeds im Modell; jede steht in `tests/test_claims.py`.

| Frage | Befund | Voraussetzung |
|---|---|---|
| Was kostet die Landlast? (F1) | Bei „Älteste zuerst“ und Last* verliert der Umschlag beim Laden 16,8 bis 17,7 %, beim Löschen 5,0 bis 9,4 % gegen Last 0; in 12 von 12 Einstellungen deutlich. Bei Last 8 sind es 34,7 bis 38,9 % | Alle drei Bauarten, 3 und 6 Fahrzeuge je Brücke, Annahmen der Landseite wie oben |
| Laden gegen Löschen (F2) | Bei Last 8 (Laden) und Last 4 (Löschen) kostet die Landlast beim Laden mehr: 35,3 % (Laden, Last 8) gegen 17,4 % (Löschen, Last 4). Bei gleicher Lkw-Zahl ist der Verlust in beiden Betrieben ähnlich (Last 4: 17,4 % gegen 17,4 %; Last 8: 35,3 % gegen 37,6 %); „Laden leidet mehr“ gilt nur, wenn das Laden die doppelte Lkw-Zahl bekommt | Mittel der Einstellungen je Betrieb, „Älteste zuerst“. Beide Lasten wurden vor dem Bau nach einer Überschlagsrechnung als gleich stark für den Kran gewählt; diese Rechnung ist nicht Teil der Demo, und die gemessene Auslastung des Krans stimmt nur grob überein (im Mittel 79 % beim Laden mit Last 8, 87 % beim Löschen mit Last 4) |
| Wer zahlt? (F3) | „Schiff vor Land“ liegt im Umschlag im Mittel 12,4 Prozentpunkte über „Land vor Schiff“ (je Einstellung 5,1 bis 19,1); in 12 von 12 Einstellungen mindestens so hoch | Last*, des Umschlags ohne Landlast |
| Wer zahlt? (F4) | Die Lkw warten bei „Land vor Schiff“ 66 bis 81 s auf den Kran, bei „Schiff vor Land“ 438 bis 3 303 s; in 12 von 12 Einstellungen höchstens halb so lang. Beim Löschen sind die hohen Werte von „Schiff vor Land“ (2 440 bis 3 303 s; ATT mit 3 Fahrzeugen: 613 s) schon bei Last* ein Zeichen von Überlast (Rückstau vor den Landplätzen): Sie sind zum Teil an die Lauflänge gebunden, keine Werte eines Gleichgewichts (Grenzen 4) | Last* |
| Wer wartet auf wen? (F5) | Bei „Land vor Schiff“ verbringen die Lkw 50 bis 80 % ihrer Wartezeit hinter einem Schiffsauftrag, bei „Schiff vor Land“ warten die Schiffsaufträge 2 bis 19 % hinter einem Landauftrag | Nicht unterbrechend, Last* |
| Wie sicher sind die Annahmen? (F10b) | Die Reihenfolge L vor Ä vor S bei der Lkw-Wartezeit bleibt bei allen 7 Änderungen (ein Landplatz, zwei Landplätze, Positionieren 10 s, nur Anlieferung, nur Abholung, Landzone am Schiffsende, Spitzenprofil) in beiden Betrieben bestehen | Nur ATT mit Rahmen, 6 Fahrzeuge je Brücke, Last*; je eine Änderung |
| Landplätze | Mit einem statt vier Landplätzen sinkt die Wartezeit der Lkw auf den Kran bei „Schiff vor Land“ von 693 auf 291 s, die Verweilzeit bleibt bei 919 s: Die Wartezeit zählt erst ab dem Landplatz (bei „Älteste zuerst“ steigt die Verweilzeit dagegen von 348 auf 438 s) | Laden, ATT mit Rahmen, 6 Fahrzeuge je Brücke, Last 4 |
| Kein Stillstand (F11) | 0 von 11 700 Läufen verklemmt, kein Fehler, kein Fund des Prüfers; der längste Lauf dauert 38,0 h | Die Lkw kommen, solange das Schiff arbeitet; alle angekommenen Lkw werden bedient |

## Ehrliche Grenzen

1. **Die Lkw-Ankünfte sind ein Zufallsstrom ohne Muster:** gleich wahrscheinlicher Block, gleich wahrscheinliche Stelle im Stapel; kein Beleg, kein Betriebsmuster. Ein Spitzenprofil ist als Annahme E7 dabei; es verlängert die Lkw-Wartezeit bei „Älteste zuerst“ um 9,9 % (Laden) und 8,0 % (Löschen), bei deutlicher Streuung (siehe F10a).
2. **Kein Umstapeln** (begünstigt den Lkw; ein Lager mit Gedächtnis ist nicht modelliert). Landzone, 30 s Positionieren, vier Landplätze und der Anteil der Abholungen (die Hälfte) sind **Annahmen ohne Beleg**;
   die Seite zeigt ihre Wirkung je einzeln (E1 bis E6), mehrere zugleich sind nicht gerechnet.
3. **Nicht unterbrechend**, ein Kran je Block, kein Tor, keine Termine, kein Fernbediener, kein Vorab, keine Freiheit in der Ladefolge. Ob Vorab oder Freiheit die Landlast auffangen, ist **nicht gemessen**.
4. **Überlast:** Bei „Schiff vor Land“ zeigt das Löschen schon bei Last* einen Rückstau vor den Landplätzen (ATT mit 3 Fahrzeugen ausgenommen), das Laden bei Last 8, gedeutet als Überlast (keine eigene Messgröße); dort sind die Lkw-Mittel zum Teil an die Lauflänge gebunden (es kommen Lkw, solange das Schiff arbeitet), keine Werte eines Gleichgewichts. Bei „Älteste zuerst“ und „Land vor Schiff“ gibt es beim Löschen mit Last 4 keinen Rückstau vor den Landplätzen und bei Last 8 nur einen kleinen.
5. **Hohe Auslastung:** Bei Last* und „Älteste zuerst“ arbeitet der Kran bis zum Schiffsende im Mittel der Blöcke zu 67 bis 90 % der Zeit (Schiffs- und Landaufträge zusammen). Die Aussagen „bei Last*“ gelten für diese hohe Auslastung.
6. Die Aussagen der Vormessung, die nicht bestanden haben, und die geänderte Lauflängenschranke stehen oben und auf der Seite.

**Nicht validiert.** Keine Betriebsdaten; die Zahlen zeigen, wie sich dieses Modell verhält, nicht was ein bestimmtes Terminal leistet.

## Verifikation

* **Ohne Landlast gleich dem Kern:** Mit Last 0 entstehen dieselben Protokollsätze wie im Kern, mit jeder der fünf Regeln, in allen Betrieben und Bauarten (`tests/test_oracle_kai_schiff_lkw.py`, `tests/test_auswertung.py`).
* **Orakel** (`tests/test_oracle_kai_schiff_lkw.py`): eigene Formeln für die Fahrzeit und das Greifen des Krans, die Dauer der Landaufträge (Abholung und Anlieferung, Stand des Krans aus dem Protokoll nachgezählt), Abfahrt der Lkw,
  nie mehr Lkw als Landplätze, Umschlag „ganz“ und Brückengrenze aus dem Protokoll, die fünf Vorrangregeln an jeder Entscheidung des Protokolls, die Kennzahlen der Lkw auf einem zweiten Rechenweg.
* **Protokollprüfer:** ohne Befund für jeden Betrieb, jede Bauart und jede Regel (`tests/test_draufsicht.py`) und in jedem der 11 700 vorgerechneten Läufe (`tests/test_precomputed.py`).
* **Kontrolle gegen die Rohdaten:** Die Bestätigungsmessung vor dem Bau hat dieselben 11 700 Läufe gerechnet. `tests/test_kontrolle_zahlen.py` vergleicht sie Lauf für Lauf mit `precomputed.json` (Unterschied höchstens 1e-9)
  und rechnet F1, F3, F4 und F11 aus den Rohdaten neu; die Rohdaten liegen nicht in diesem Repo, ohne sie wird übersprungen.
* **Draufsicht:** Sie ist die Kern-Vorlage, zur Laufzeit um Lkw, Landplätze und Schlangen ergänzt (`slk_szene_land.py`); der Kern bleibt unverändert. Das Zeichenskript wird mit Node abgespielt (ohne Node übersprungen).
* **Zweite Umsetzung und Verklemmungssuche:** Der Baustein der Landseite wurde vor dem Bau von einer zweiten, nur nach der Beschreibung gebauten Umsetzung nachgerechnet und gezielt auf Verklemmungen abgesucht
  (Ergebnisberichte außerhalb dieses Repos; keine ihrer Zahlen steht hier, und die Tests wiederholen sie nicht). Beide Umsetzungen sind KI-gestützt entstanden, vom selben Modell: unabhängig im Vorgehen, nicht im Urheber.
* **Oberfläche:** AppTest (Knöpfe, Auswahlen, Adresszeile, Last 0), Presets, Layout, Urteils-Texte als reine Funktionen.

## Tests

**262 Tests** (`pytest tests/`): Orakel, Auswertung, vorgerechnete Werte, Urteile, Claims für jede Zahl dieser README und der Seite, Kontrolle gegen die Rohdaten, Seite (AppTest), Layout, Presets, Fußzeile, Draufsicht,
Kernkopie (Prüfsummen, `tests/kern_pruefsummen.json`) und die Kerntests. Die Läufe der Seite rechnen live.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `slk_constants.py` | Regler, Raster, Presets, Farben |
| `slk_evaluation.py` | Einzellauf, Kennzahlen, vorgerechnete Werte, Zahlenformate |
| `slk_urteile.py` | Die Aussagen F1 bis F11 und die Urteils-Texte der Seite |
| `slk_visualization.py` | Plotly-Abbildungen |
| `slk_presets.py` | Permalink, Schnellstart, Zufalls-Seed |
| `slk_szene_land.py` | Draufsicht mit Lkw: Ergänzung der Kern-Vorlage |
| `slk_pdf_export.py`, `slk_layout.py` | PDF-Bericht, fester Kopf |
| `ts_land.py`, `ts_land_maass.py`, `ts_land_pruefer.py` | Der Baustein Landseite (Unterklasse des Terminals), seine Kennzahlen und sein Protokollprüfer |
| `ts_takt.py`, `ts_sim.py` | Ereignisschleife (SimPy) und Abläufe |
| `tk_zufall.py`, `tk_anlage.py`, `tk_regeln.py` | Zufall, Anlage und Containerdaten, Schnittstelle der Regeln |
| `tk_protokoll.py`, `tk_masse.py`, `tk_pruefer.py` | Ablaufprotokoll, Maße, Prüfer |
| `tk_szene.py`, `tk_draufsicht.html` | Draufsicht: Protokoll → Zeitleisten, Zeichnen im Browser |
| `modul_frisch.py` | Neu laden nach einem Update |
| `precomputed.json`, `generate_precomputed.py` | Vorgerechnete Läufe (234 Einstellungen × 50 Zufalls-Seeds) |
| `tools/kern_abgleich.py` | Kopie des Kerns mit der Quelle vergleichen (nur dort, wo die Quelle liegt) |
| `tests/` | siehe Tests |

Die `tk_`- und `ts_`-Dateien und die `test_kern_*`-Tests sind unveränderte Kopien aus der gemeinsamen Quelle der Reihe (`tests/test_kern_kopie.py`).

## Bewusst nicht umgesetzt

Umstapeln, ein zweiter Kran je Block, Tor und Termine, Vorab-Auslagern und Freiheit in der Ladefolge zusammen mit der Landlast, Ankunftsmuster aus Betriebsdaten, freie Regler für Positionieren, Anteil der Abholungen und Spitzenprofil,
mehrere Annahmen zugleich ändern.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

Die Werte neu vorrechnen (rund 11 Minuten mit 12 Prozessen, gemessen beim Bau; hängt vom Rechner ab): `python generate_precomputed.py 12`.

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, SimPy, NumPy, Plotly und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
