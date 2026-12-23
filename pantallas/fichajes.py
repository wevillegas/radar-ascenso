"""Cómo ficha San Martín frente a los otros clubes."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from radar import config, evaluacion, hallazgos
from pantallas.comun import GRAFITO, GRIS, ROJO, barras, cargar, ejes, enumerar, fila_datos, limpiar, miles, numero, porcentaje, tabla

# El texto sale de las mismas constantes que usan las reglas: si cambia un umbral, cambia el texto
ETIQUETAS_TEXTO = (f"{evaluacion.SE_AFIANZO}: jugó el {evaluacion.MINUTOS_AFIANZADO * 100:.0f}% de los minutos o más. "
                   f"{evaluacion.ALTERNO}: del {evaluacion.MINUTOS_ALTERNO * 100:.0f} al {evaluacion.MINUTOS_AFIANZADO * 100:.0f}%. "
                   f"{evaluacion.JUGO_POCO}: menos del {evaluacion.MINUTOS_ALTERNO * 100:.0f}%. Miden si jugó, no si jugó bien.")
ORIGENES = ["Primera", "Primera Nacional", "Exterior", "Otras o sin identificar"]


def pagina():
    datos, _, fichajes = cargar()
    h = hallazgos.calcular(datos, fichajes, config.SAN_MARTIN)
    f = fichajes.assign(propio=fichajes["club_id"] == config.SAN_MARTIN)
    con_datos = f[f["participacion"].notna()]
    propios, resto = con_datos[con_datos["propio"]], con_datos[~con_datos["propio"]]
    temporadas = sorted(int(t) for t in f["temporada"].unique())

    st.title("Cómo ficha San Martín")
    st.markdown(f"Refuerzos de los mercados de verano de {enumerar(temporadas)}, comparados con los otros clubes de la Primera Nacional.")

    fila_datos([("Refuerzos de San Martín", h["refuerzos_sm"], f"{h['refuerzos_sm'] - h['con_datos_sm']} sin minutos en la API"),
                ("Jugaron la mitad o más", f'<span class="san-martin">{porcentaje(h["titulares_sm"])}</span>', f"{h['titulares_sm_n']} de {h['con_datos_sm']} con datos"),
                ("En los otros clubes", porcentaje(h["titulares_resto"]), f"De {miles(h['con_datos_resto'])} con datos")])
    st.caption(":material/info: Son pocos refuerzos de San Martín: la diferencia con los otros clubes puede ser en parte casualidad.")

    nube(propios, resto)

    izq, der = st.columns(2, gap="medium")
    with izq.container(border=True, key="panel-fichajes-1", height="stretch"):
        st.subheader("Cuánto jugaron")
        orden = evaluacion.CON_MINUTOS
        barras(orden, [(f"{nombre} ({miles(len(d))})", [(d["etiqueta"] == e).mean() * 100 for e in orden], color)
                       for nombre, d, color in (("San Martín", propios, ROJO), ("Otros clubes", resto, GRIS))])
        st.caption(ETIQUETAS_TEXTO + " Solo los que tienen minutos en la API.")
    with der.container(border=True, key="panel-fichajes-2", height="stretch"):
        st.subheader("De dónde vienen")
        # Solo los mercados con categorías del año anterior cargadas: sin ellas casi todos saldrían «sin identificar»
        o = f[f["origen"].notna()]
        con_origen = sorted(int(t) for t in o["temporada"].unique())
        sin_origen = [t for t in temporadas if t not in con_origen]
        barras(ORIGENES, [(f"San Martín ({o['propio'].sum()})", [(o.loc[o["propio"], "origen"] == x).mean() * 100 for x in ORIGENES], ROJO),
                          (f"Otros clubes ({miles((~o['propio']).sum())})", [(o.loc[~o["propio"], "origen"] == x).mean() * 100 for x in ORIGENES], GRIS)])
        st.caption(f"Categoría en la que jugaba el club de origen el año anterior al pase. Mercados de {enumerar(con_origen)}"
                   + (f": no hay categorías de {enumerar([t - 1 for t in sin_origen])} para ubicar a los de {enumerar(sin_origen)}." if sin_origen else "."))

    izq, der = st.columns(2, gap="medium")
    with izq.container(border=True, key="panel-fichajes-3", height="stretch"):
        st.subheader("A qué edad terminan jugando")
        por_edad = hallazgos.titulares_por_edad(resto) * 100
        barras(list(por_edad.index), [(f"Otros clubes ({miles(len(resto))})", list(por_edad), GRIS)])
        st.caption("Parte de los refuerzos de los otros clubes que jugó la mitad de los minutos o más, según su edad.")
    with der.container(border=True, key="panel-fichajes-4", height="stretch"):
        st.subheader("Qué dice")
        cuenta = propios["etiqueta"].value_counts()
        st.markdown(f"- **De los {len(propios)} refuerzos de San Martín con datos, {cuenta.get(evaluacion.SE_AFIANZO, 0)} se afianzaron, "
                    f"{cuenta.get(evaluacion.ALTERNO, 0)} alternaron y {cuenta.get(evaluacion.JUGO_POCO, 0)} jugaron poco.** "
                    f"En los otros clubes se afianzó el {porcentaje((resto['etiqueta'] == evaluacion.SE_AFIANZO).mean())}.\n"
                    f"- **Los más grandes juegan más.** Los de {hallazgos.TRAMOS[2]} años o más llegan a la mitad de los minutos más seguido que los "
                    f"menores de {hallazgos.TRAMOS[1]}: {porcentaje(h['titulares_mayores'])} contra {porcentaje(h['titulares_jovenes'])}.\n"
                    f"- Con {len(propios)} casos, cualquier diferencia de San Martín puede ser en parte casualidad.")

    st.header("Los refuerzos de San Martín")
    t = st.segmented_control("Mercado de verano de", sorted(temporadas, reverse=True), default=max(temporadas), required=True,
                             key="f_mercado", persist_state="session")
    lista = f[f["propio"] & (f["temporada"] == t)].copy()
    lista["orden"] = lista["etiqueta"].map({e: i for i, e in enumerate(evaluacion.ETIQUETAS)})
    lista = lista.sort_values(["orden", "participacion"], ascending=[True, False])
    cuadro = pd.DataFrame({"Jugador": lista["nombre"], "Cuánto jugó": lista["etiqueta"], "% de minutos": lista["participacion"].map(porcentaje),
                           "Partidos": lista["partidos"].map(lambda v: numero(v, 0)), "Goles": lista["goles"].map(lambda v: numero(v, 0)), "Edad": lista["edad"].map(lambda v: numero(v, 0)),
                           "Viene de": lista["club_origen"], "Categoría de origen": lista["origen"]}).reset_index(drop=True)
    st.dataframe(tabla(cuadro), hide_index=True, height="content",
                 column_config={"Jugador": st.column_config.TextColumn(),
                                "Cuánto jugó": st.column_config.TextColumn(help=ETIQUETAS_TEXTO + f" {evaluacion.SIN_MINUTOS}: la API trae sus partidos y goles, pero no sus minutos; no se estiman. "
                                                                    f"{evaluacion.SIN_DATOS}: la API no lo tiene en el club, o su dato mezcla a dos personas."),
                                "% de minutos": st.column_config.TextColumn(help="Parte de los minutos de su equipo que jugó. Raya: la API no trae sus minutos.")})

    faltan = h["peor_cobertura_sm"]
    with st.container(border=True, key="panel-fichajes-5"):
        st.subheader("Cómo leerlo")
        st.markdown("- Las etiquetas miden solo minutos: dicen si jugó, no si jugó bien.\n"
                    "- Son pocos refuerzos: la diferencia con los otros clubes puede ser en parte casualidad.\n"
                    + (f"- De San Martín en {faltan[1]} está cargado el {porcentaje(faltan[0])} de los titulares. " if faltan else "- ")
                    + f"«{evaluacion.SIN_DATOS}» y «{evaluacion.SIN_MINUTOS}» no quieren decir que no haya jugado, y no cuentan en los porcentajes.")


def nube(propios, resto):
    """Cada refuerzo con datos: minutos que jugó contra su edad. San Martín en cuadrados rojos, el resto en puntos grises."""
    fig = go.Figure()
    for grupo, nombre, forma, tam, color in ((resto, f"Otros clubes ({miles(len(resto))})", "circle", 5, "#B9C0CB"),
                                             (propios, f"San Martín ({len(propios)})", "square", 9, ROJO)):
        fig.add_scatter(x=grupo["participacion"] * 100, y=grupo["edad"], mode="markers", name=nombre, text=grupo["nombre"],
                        marker=dict(symbol=forma, size=tam, color=color, line=dict(width=1, color="#FFFFFF")),
                        hovertemplate="%{text}<br>%{x:.0f}% de minutos, %{y:.0f} años<extra></extra>")
    fig.add_vline(x=evaluacion.MINUTOS_AFIANZADO * 100, line=dict(color=GRAFITO, dash="dot", width=1))
    fig.add_annotation(x=evaluacion.MINUTOS_AFIANZADO * 100, y=1, yref="paper", xanchor="left", yanchor="top", text=" La mitad de los minutos",
                       showarrow=False, font=dict(color=GRAFITO, size=11))
    ejes(fig, "% de minutos que jugó en su nuevo club", "Edad")
    fig.update_xaxes(range=[-2, 102], ticksuffix="%")
    limpiar(fig, 340).update_layout(margin=dict(l=0, r=8, t=30, b=0))
    with st.container(border=True, key="panel-fichajes-6"):
        st.subheader("Cada refuerzo: cuánto jugó y qué edad tenía")
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        st.caption("A la derecha de la línea, los que jugaron la mitad de los minutos o más. Los cuadrados rojos son de San Martín: "
                   f"el {porcentaje((propios['participacion'] < evaluacion.MINUTOS_AFIANZADO).mean())} queda a la izquierda.")
