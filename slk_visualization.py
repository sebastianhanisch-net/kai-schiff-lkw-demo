"""Plotly-Abbildungen. Alle Achsen sind gesperrt, damit Touch-Scrollen nicht am Diagramm hängen bleibt."""

import plotly.graph_objects as go
from plotly.subplots import make_subplots

import slk_constants as C

ZUSTAND_NAME = {"S": "unter einem Schiffsauftrag", "H": "Kran hält mit Container", "L": "unter einem Landauftrag", "frei": "Kran frei"}
ZUSTAND_FARBE = {"S": "#1f6feb", "H": "#7aa7e8", "L": "#c4652f", "frei": "#b8bec8"}


def _fest(fig, hoehe):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    fig.update_layout(height=hoehe, margin=dict(l=10, r=10, t=90, b=10), legend=dict(orientation="h", yanchor="bottom", y=1.14, x=0), separators=", ")
    return fig


def umschlag_ueber_last(je: dict, grenzen: dict):
    """Umschlag über der Last, eine Linie je Regel, ein Feld je Betrieb. `je`: Betrieb → Regel → {Last: Mittel (oder None)}; `grenzen`: Betrieb → G.
    Bei Last 0 hat die Regel keine Wirkung: alle Linien beginnen im selben Punkt."""
    fig = make_subplots(rows=1, cols=len(je), subplot_titles=[C.BETRIEB_NAME[b] for b in je], shared_yaxes=True)
    for spalte, (betrieb, regeln) in enumerate(je.items(), 1):
        for regel, reihe in regeln.items():
            fig.add_trace(go.Scatter(x=["%d" % x for x in reihe], y=list(reihe.values()), mode="lines+markers", name=C.REGEL_NAME[regel], legendgroup=regel,
                                     showlegend=spalte == 1, line=dict(color=C.REGEL_FARBE[regel], width=2),
                                     hovertemplate="Last %{x}: %{y:.1f}<extra>" + C.REGEL_NAME[regel] + "</extra>"), row=1, col=spalte)
        g = grenzen[betrieb]
        achse = "" if spalte == 1 else str(spalte)
        fig.add_shape(type="line", x0=0, x1=1, xref="x%s domain" % achse, y0=g, y1=g, yref="y%s" % achse, line=dict(color=C.FARBE_GRENZE, width=1, dash="dash"))
        fig.add_annotation(text="Brückengrenze", x=1, xref="x%s domain" % achse, y=g, yref="y%s" % achse, yanchor="bottom", xanchor="right", showarrow=False,
                           font=dict(color=C.FARBE_GRENZE, size=11))
        fig.update_xaxes(type="category", title="Lkw je Stunde und Block", row=1, col=spalte)
    fig.update_yaxes(title="Container je Brückenstunde", row=1, col=1)
    return _fest(fig, 380)


def zahlt(punkte: list):
    """Wer zahlt? Jede Regel ein Punkt: waagerecht der Verlust an Umschlag, senkrecht die Wartezeit der Lkw auf den Kran. `punkte`: (Regel, Verlust %, Sekunden)."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[p[1] for p in punkte], y=[p[2] for p in punkte], mode="lines", line=dict(color=C.FARBE_GRENZE, width=1, dash="dot"),
                             showlegend=False, hoverinfo="skip"))
    for regel, v, s in punkte:
        fig.add_trace(go.Scatter(x=[v], y=[s], mode="markers+text", text=[C.REGEL_KURZ[regel]], textposition="top center", name=C.REGEL_NAME[regel],
                                 marker=dict(color=C.REGEL_FARBE[regel], size=14),
                                 hovertemplate=C.REGEL_NAME[regel] + ": Verlust %{x:.1f} %, Lkw warten %{y:.0f} s<extra></extra>"))
    fig.update_xaxes(title="Verlust an Umschlag gegen Last 0 (% des Umschlags ohne Landlast)", rangemode="tozero")
    fig.update_yaxes(title="Wartezeit der Lkw auf den Stapelkran (s)", rangemode="tozero")
    return _fest(fig, 380)


def wer_wartet(je: dict, titel_lkw: str = "Lkw-Aufträge", titel_see: str = "Schiffsaufträge"):
    """Wartezeit eines Auftrags auf den Stapelkran, zerlegt nach dem, was der Kran in dieser Zeit tut. `je`: {"lkw": {Regel: {Zustand: s}}, "see": {…}}."""
    fig = make_subplots(rows=1, cols=2, subplot_titles=[titel_lkw, titel_see], shared_yaxes=True)
    for spalte, art in enumerate(("lkw", "see"), 1):
        for zustand in ("S", "H", "L", "frei"):
            fig.add_trace(go.Bar(y=[C.REGEL_KURZ[r] for r in je[art]], x=[je[art][r][zustand] for r in je[art]], orientation="h", name=ZUSTAND_NAME[zustand],
                                 legendgroup=zustand, showlegend=spalte == 1, marker=dict(color=ZUSTAND_FARBE[zustand]),
                                 hovertemplate="%{y}: %{x:.0f} s<extra>" + ZUSTAND_NAME[zustand] + "</extra>"), row=1, col=spalte)
        fig.update_xaxes(title="Wartezeit auf den Kran (s)", row=1, col=spalte)
    fig.update_yaxes(autorange="reversed", title="Regel")
    fig.update_layout(barmode="stack")
    return _fest(fig, 360)


def ueberlast(je: dict):
    """Lkw-Wartezeit und Verlust über der Last 2, 4, 8, eine Linie je Regel. `je`: Regel → {Last: (Sekunden, Verlust %)}."""
    fig = make_subplots(rows=1, cols=2, subplot_titles=["Wartezeit der Lkw auf den Kran (s)", "Verlust an Umschlag (%)"])
    for regel, reihe in je.items():
        for spalte, i in ((1, 0), (2, 1)):
            fig.add_trace(go.Scatter(x=["%d" % x for x in reihe], y=[v[i] for v in reihe.values()], mode="lines+markers", name=C.REGEL_NAME[regel], legendgroup=regel,
                                     showlegend=spalte == 1, line=dict(color=C.REGEL_FARBE[regel], width=2),
                                     hovertemplate="Last %{x}: %{y:.1f}<extra>" + C.REGEL_NAME[regel] + "</extra>"), row=1, col=spalte)
            fig.update_xaxes(type="category", title="Lkw je Stunde und Block", row=1, col=spalte)
    return _fest(fig, 360)
