"""Carga de datos, formatos y gráficos que comparten las pantallas."""
from html import escape
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from radar import evaluacion, informe
from radar.carga import motor

# Un color, un significado: azul = el candidato, rojo = San Martín, gris = el resto
TINTA = "#161A21"
GRAFITO = "#59606C"     # texto secundario
AZUL = "#24456E"        # el candidato
AZUL_CLARO = "#7F9BC0"  # segundo candidato al comparar
ROJO = "#C8102E"        # San Martín
ROJO_MEDIO = "#E58A97"  # segundo jugador de San Martín
GRIS = "#9AA1AD"        # otros clubes
LINEA = "#E6E8EC"
RIEL = "#EEF0F3"
FUENTE = "Barlow, sans-serif"
PLURALES = {"Defensor": "defensores", "Mediocampista": "mediocampistas", "Delantero": "delanteros", "Arquero": "arqueros"}
ESTILO = Path(__file__).resolve().parent.parent / "estilo.css"
PAGINAS = {}   # las completa app.py, para poder saltar de una pantalla a otra


@st.cache_data(ttl=3600)
def cargar():
    engine = motor()
    jugadores = pd.read_sql("SELECT v.*, c.p_goles, c.p_continuidad, c.p_disciplina, c.dudoso FROM v_jugador_temporada v "
                            "JOIN comparacion c ON c.jugador_id = v.jugador_id AND c.temporada = v.temporada", engine)
    pases = pd.read_sql("SELECT * FROM pase ORDER BY fecha, pase_id", engine)
    fichajes = pd.read_sql("SELECT f.*, c.nombre AS club FROM fichaje f JOIN club c ON c.club_id = f.club_id", engine)
    return informe.completar(jugadores), pases, fichajes


def numero(valor, decimales=1, sufijo=""):
    return "–" if pd.isna(valor) else informe.coma(valor, decimales) + sufijo


def limpiar(fig, alto):
    fig.update_layout(height=alto, margin=dict(l=0, r=36, t=8, b=0), plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                      font=dict(family=FUENTE, size=13, color=TINTA), legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, traceorder="normal",
                                                                              title=None, font=dict(size=12, color=GRAFITO)),
                      bargap=0.42, bargroupgap=0.1, separators=",.", hoverlabel=dict(font=dict(family=FUENTE, color=TINTA), bgcolor="#FFFFFF", bordercolor=LINEA))
    return fig


def ejes(fig, x, y):
    """Ejes de los gráficos de puntos: grilla fina, rótulos chicos en gris."""
    base = dict(showgrid=True, gridcolor=LINEA, zeroline=False, showline=True, linecolor="#C9CED6", tickfont=dict(color=GRAFITO, size=11),
                title_font=dict(color=GRAFITO, size=12), fixedrange=True)
    fig.update_xaxes(title_text=x, **base)
    fig.update_yaxes(title_text=y, **base)
    return fig


def barras(categorias, series, sufijo="%", maximo=100, leyenda=True):
    """Barras horizontales finas con el valor escrito. series: lista de (nombre, valores, color).
    Los porcentajes van siempre de 0 a 100 para que los gráficos se puedan comparar entre sí."""
    fig = go.Figure()
    if len(series) == 1:   # con una sola serie, un riel hasta 100 muestra cuánto falta
        fig.add_bar(y=categorias, x=[maximo] * len(categorias), orientation="h", marker=dict(color=RIEL), hoverinfo="skip", showlegend=False)
        fig.update_layout(barmode="overlay")
    for nombre, valores, color in series:
        # color puede ser uno solo o uno por categoría (para destacar una barra)
        fig.add_bar(name=nombre, y=categorias, x=valores, orientation="h", marker=dict(color=color, line=dict(width=0)),
                    text=[f"{v:.0f}{sufijo}" for v in valores], textposition="outside", cliponaxis=False,
                    textfont=dict(size=12, color=TINTA), hovertemplate="%{y}: %{text}<extra>" + nombre + "</extra>")
    fig.update_xaxes(range=[0, maximo * 1.1], visible=False)
    fig.update_yaxes(autorange="reversed", ticklabelstandoff=8, tickfont=dict(color=GRAFITO, size=12))
    alto = (44 if leyenda else 12) + len(categorias) * (22 + 16 * len(series))
    fig.update_layout(showlegend=leyenda)
    st.plotly_chart(limpiar(fig, alto), width="stretch", config={"displayModeBar": False})
    # Los mismos valores en texto, para lectores de pantalla (el gráfico es una imagen para ellos)
    texto = " ".join(f"{c}: " + ", ".join(f"{nombre} {v:.0f}{sufijo}" for nombre, v, _ in ((n, vals[i], col) for n, vals, col in series)) + "."
                     for i, c in enumerate(categorias))
    st.html(f'<p class="solo-lector">{texto}</p>')


def fila_datos(items):
    """Fila compacta de datos: [(rótulo, valor, base o "")]. La base dice sobre qué se calculó."""
    celdas = "".join(f'<div><dt>{escape(r)}</dt><dd>{v}</dd>' + (f'<span>{escape(b)}</span>' if b else "") + "</div>" for r, v, b in items)
    st.html(f'<dl class="datos">{celdas}</dl>')


# La recomendación nunca va solo con color: siempre está el texto, y en la ficha además un ícono
ICONOS = {evaluacion.IR_A_VERLO: ":material/visibility:", evaluacion.SEGUIRLO: ":material/bookmark:", evaluacion.FALTAN_DATOS: ":material/help:"}
COLORES_BADGE = {evaluacion.IR_A_VERLO: "blue", evaluacion.SEGUIRLO: "gray", evaluacion.FALTAN_DATOS: "orange"}
ESTILO_TABLA = {evaluacion.IR_A_VERLO: "background-color: #DCE6F3; font-weight: 600", evaluacion.SEGUIRLO: "",
                evaluacion.FALTAN_DATOS: "color: #59606C; font-style: italic"}


def tabla(df, decimales=None):
    """Styler común: rayas donde falta un dato, el nombre en tinta y la recomendación resaltada (con su texto siempre visible).
    decimales: {columna: decimales} para los números con coma."""
    estilo = df.style.format(na_rep="–")
    for columna, d in (decimales or {}).items():
        estilo = estilo.format(lambda v, d=d: numero(v, d), subset=[columna])
    if "Jugador" in df:
        estilo = estilo.map(lambda _: f"color: {TINTA}", subset=["Jugador"])
    if "Recomendación" in df:
        estilo = estilo.map(lambda v: ESTILO_TABLA.get(v, ""), subset=["Recomendación"])
    return estilo


def recomendacion(j):
    """Título de la recomendación con su ícono, para la ficha."""
    rec, motivos = evaluacion.recomendar(j)
    return rec, motivos, f"{ICONOS[rec]} {rec}"


def miles(n):
    return f"{n:,.0f}".replace(",", ".")


def porcentaje(valor):
    return "–" if pd.isna(valor) else f"{valor * 100:.0f}%"


def enumerar(valores):
    valores = [str(v) for v in valores]
    return valores[0] if len(valores) == 1 else ", ".join(valores[:-1]) + " y " + valores[-1]
