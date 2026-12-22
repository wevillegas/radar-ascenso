"""Carga de datos, formatos y gráficos que comparten las pantallas."""
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from radar import informe
from radar.carga import motor

COLORES = ["#257de0", "#f47230", "#00b894"]
GRIS = "#b9b5b0"
ESTILO = Path(__file__).resolve().parent.parent / "estilo.css"
PAGINAS = {}   # las completa app.py, para poder saltar de una pantalla a otra


@st.cache_data(ttl=3600)
def cargar():
    engine = motor()
    jugadores = pd.read_sql("SELECT v.*, n.nota, n.p_goles, n.p_continuidad, n.p_equipo, n.p_disciplina, n.dudoso FROM v_jugador_temporada v "
                            "JOIN nota n ON n.jugador_id = v.jugador_id AND n.temporada = v.temporada", engine)
    pases = pd.read_sql("SELECT * FROM pase ORDER BY fecha, pase_id", engine)
    fichajes = pd.read_sql("SELECT f.*, c.nombre AS club FROM fichaje f JOIN club c ON c.club_id = f.club_id", engine)
    return informe.completar(jugadores), pases, fichajes


def numero(valor, decimales=1, sufijo=""):
    return "–" if pd.isna(valor) else informe.coma(valor, decimales) + sufijo


def limpiar(fig, alto):
    fig.update_layout(height=alto, margin=dict(l=0, r=30, t=10, b=0), plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                      font=dict(size=14, color="#1F1D1B"), legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, traceorder="normal"),
                      bargap=0.35, bargroupgap=0.12)
    return fig


def barras(categorias, series, alto, sufijo="", maximo=105):
    """Barras horizontales. series: lista de (nombre, valores, color)."""
    fig = go.Figure()
    for nombre, valores, color in series:
        fig.add_bar(name=nombre, y=categorias, x=valores, orientation="h", marker=dict(color=color, cornerradius=4),
                    text=[f"{v:.0f}{sufijo}" for v in valores], textposition="outside", cliponaxis=False,
                    hovertemplate="%{y}: %{text}<extra>" + nombre + "</extra>")
    fig.update_xaxes(range=[0, maximo], visible=False)
    fig.update_yaxes(autorange="reversed")
    st.plotly_chart(limpiar(fig, alto), width="stretch", config={"displayModeBar": False})


def miles(n):
    return f"{n:,.0f}".replace(",", ".")


def porcentaje(valor):
    return "–" if pd.isna(valor) else f"{valor * 100:.0f}%"
