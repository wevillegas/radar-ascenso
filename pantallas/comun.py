"""Carga de datos, formatos y gráficos que comparten las pantallas."""
from html import escape
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from radar import informe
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
    jugadores = pd.read_sql("SELECT v.*, n.nota, n.p_goles, n.p_continuidad, n.p_equipo, n.p_disciplina, n.dudoso FROM v_jugador_temporada v "
                            "JOIN nota n ON n.jugador_id = v.jugador_id AND n.temporada = v.temporada", engine)
    pases = pd.read_sql("SELECT * FROM pase ORDER BY fecha, pase_id", engine)
    fichajes = pd.read_sql("SELECT f.*, c.nombre AS club FROM fichaje f JOIN club c ON c.club_id = f.club_id", engine)
    return informe.completar(jugadores), pases, fichajes


def numero(valor, decimales=1, sufijo=""):
    return "–" if pd.isna(valor) else informe.coma(valor, decimales) + sufijo


def limpiar(fig, alto):
    fig.update_layout(height=alto, margin=dict(l=0, r=36, t=8, b=0), plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                      font=dict(family=FUENTE, size=13, color=TINTA), legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, traceorder="normal",
                                                                              title=None, font=dict(size=12, color=GRAFITO)),
                      bargap=0.42, bargroupgap=0.1, hoverlabel=dict(font=dict(family=FUENTE, color=TINTA), bgcolor="#FFFFFF", bordercolor=LINEA))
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


def sombrear_nota(valor):
    """Fondo de celda según la nota (más azul, más alta). El número queda escrito y con buen contraste."""
    if pd.isna(valor):
        return ""
    return f"background-color: rgba(47, 100, 170, {max(0.0, (valor - 1) / 9) * 0.3:.2f})"


def tabla_notas(df, columnas=("Nota",)):
    """Styler con las notas con coma y sombreadas: es lo primero que el ojo busca en la tabla."""
    return df.style.format(lambda v: numero(v), subset=list(columnas), na_rep="–").map(sombrear_nota, subset=list(columnas))


def miles(n):
    return f"{n:,.0f}".replace(",", ".")


def porcentaje(valor):
    return "–" if pd.isna(valor) else f"{valor * 100:.0f}%"


def enumerar(valores):
    valores = [str(v) for v in valores]
    return valores[0] if len(valores) == 1 else ", ".join(valores[:-1]) + " y " + valores[-1]
