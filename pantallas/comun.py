"""Carga de datos, formatos y gráficos que comparten las pantallas."""
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from radar import informe
from radar.carga import motor

# Un color, un significado: rojo = San Martín, tinta = el candidato, gris = el resto
TINTA = "#1C1B1A"
GRAFITO = "#57534E"
ROJO = "#C8102E"
ROJO_MEDIO = "#E07A8A"
GRIS = "#8F8A84"
PIZARRA = "#4A6B85"
LINEA = "#E3E0DB"
FUENTE = "Archivo, sans-serif"
PLURALES = {"Defensor": "defensores", "Mediocampista": "mediocampistas", "Delantero": "delanteros", "Arquero": "arqueros"}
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
    fig.update_layout(height=alto, margin=dict(l=0, r=40, t=10, b=0), plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                      font=dict(family=FUENTE, size=14, color=TINTA), legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, traceorder="normal",
                                                                              title=None, font=dict(size=13)),
                      bargap=0.35, bargroupgap=0.15, hoverlabel=dict(font=dict(family=FUENTE), bgcolor="#FFFFFF", bordercolor=LINEA))
    return fig


def barras(categorias, series, sufijo="%", maximo=100):
    """Barras horizontales con el valor escrito. series: lista de (nombre, valores, color).
    Los porcentajes van siempre de 0 a 100 para que los gráficos se puedan comparar entre sí."""
    fig = go.Figure()
    for nombre, valores, color in series:
        fig.add_bar(name=nombre, y=categorias, x=valores, orientation="h", marker=dict(color=color, cornerradius=4),
                    text=[f"{v:.0f}{sufijo}" for v in valores], textposition="outside", cliponaxis=False,
                    hovertemplate="%{y}: %{text}<extra>" + nombre + "</extra>")
    fig.update_xaxes(range=[0, maximo], visible=False)
    fig.update_yaxes(autorange="reversed", ticklabelstandoff=8, tickfont=dict(color=GRAFITO))
    alto = 50 + len(categorias) * (26 + 20 * len(series))
    st.plotly_chart(limpiar(fig, alto), width="stretch", config={"displayModeBar": False})
    # Los mismos valores en texto, para lectores de pantalla (el gráfico es una imagen para ellos)
    texto = " ".join(f"{c}: " + ", ".join(f"{nombre} {v:.0f}{sufijo}" for nombre, v, _ in ((n, vals[i], col) for n, vals, col in series)) + "."
                     for i, c in enumerate(categorias))
    st.html(f'<p class="solo-lector">{texto}</p>')


def miles(n):
    return f"{n:,.0f}".replace(",", ".")


def porcentaje(valor):
    return "–" if pd.isna(valor) else f"{valor * 100:.0f}%"


def enumerar(valores):
    valores = [str(v) for v in valores]
    return valores[0] if len(valores) == 1 else ", ".join(valores[:-1]) + " y " + valores[-1]
