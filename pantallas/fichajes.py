"""Cómo ficha San Martín frente a los otros clubes."""
import pandas as pd
import streamlit as st

from radar import config, hallazgos
from radar.fichajes import NIVELES
from pantallas.comun import GRIS, ROJO, barras, cargar, enumerar, miles, numero, porcentaje

# ponytail: umbrales repetidos de radar/fichajes.nivel(); unificarlos pide tocar ese archivo (pendiente de decisión)
NIVELES_TEXTO = ("Muy bueno: nota de 7,5 o más y la mitad de los minutos. Bueno: 6,5 o más. Promedio: de 5 a 6,5. "
                 "Los tres piden al menos el 35% de los minutos. No funcionó: el resto.")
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

    with st.container(border=True):
        c1, c2, c3 = st.columns(3)
        c1.metric("Refuerzos de San Martín", h["refuerzos_sm"])
        c1.caption(f"{h['refuerzos_sm'] - h['con_datos_sm']} sin datos en la API.")
        c2.metric("Jugaron la mitad o más", porcentaje(h["titulares_sm"]))
        c2.caption(f"{h['titulares_sm_n']} de {h['con_datos_sm']} con datos.")
        c3.metric("En los otros clubes", porcentaje(h["titulares_resto"]))
        c3.caption(f"De {miles(h['con_datos_resto'])} con datos.")
    st.caption(":material/info: Son pocos refuerzos de San Martín: la diferencia con los otros clubes puede ser en parte casualidad.")

    otros = f"Otros clubes ({miles(len(resto))})"
    izq, der = st.columns(2, gap="large")
    with izq:
        st.header("Nivel de los refuerzos")
        orden = NIVELES[:-1]
        # Cada serie dice sobre cuántos se calculó: los que tienen nivel (sin «Sin datos»)
        partes = [(f"{nombre} ({miles(len(d))})", d, color) for nombre, d, color in
                  (("San Martín", propios[propios["nivel"] != "Sin datos"], ROJO), ("Otros clubes", resto[resto["nivel"] != "Sin datos"], GRIS))]
        barras(orden, [(nombre, [(d["nivel"] == n).mean() * 100 for n in orden], color) for nombre, d, color in partes])
        st.caption(NIVELES_TEXTO + " Solo los que tienen datos en la API.")
    with der:
        st.header("De dónde vienen")
        barras(ORIGENES, [(f"San Martín ({f['propio'].sum()})", [(f.loc[f["propio"], "origen"] == o).mean() * 100 for o in ORIGENES], ROJO),
                          (f"Otros clubes ({miles((~f['propio']).sum())})", [(f.loc[~f["propio"], "origen"] == o).mean() * 100 for o in ORIGENES], GRIS)])
        st.caption("Categoría en la que jugaba el club de origen el año anterior al pase.")

    izq, der = st.columns(2, gap="large")
    with izq:
        st.header("A qué edad terminan jugando")
        por_edad = hallazgos.titulares_por_edad(resto) * 100
        barras(list(por_edad.index), [(otros, list(por_edad), GRIS)])
        st.caption("Parte de los refuerzos de los otros clubes que jugó la mitad de los minutos o más, según su edad.")
    with der:
        st.header("Qué dice")
        (_, d_sm, _), (_, d_otros, _) = partes
        cuota = lambda d, n: porcentaje((d["nivel"] == n).mean())
        st.markdown(f"- **San Martín acierta y falla más que el resto.** Tiene más refuerzos «Muy bueno» ({cuota(d_sm, 'Muy bueno')} contra "
                    f"{cuota(d_otros, 'Muy bueno')}) y también más «No funcionó» ({cuota(d_sm, 'No funcionó')} contra {cuota(d_otros, 'No funcionó')}).\n"
                    f"- **Los más grandes juegan más.** Los de {hallazgos.TRAMOS[2]} años o más llegan a la mitad de los minutos más seguido que los "
                    f"menores de {hallazgos.TRAMOS[1]}: {porcentaje(h['titulares_mayores'])} contra {porcentaje(h['titulares_jovenes'])}.\n"
                    f"- Con {len(d_sm)} casos, cualquier diferencia de San Martín puede ser en parte casualidad.")

    st.header("Los refuerzos de San Martín")
    t = st.segmented_control("Mercado de verano de", sorted(temporadas, reverse=True), default=max(temporadas), required=True,
                             key="f_mercado", persist_state="session")
    lista = f[f["propio"] & (f["temporada"] == t)].copy()
    lista["orden"] = lista["nivel"].map({n: i for i, n in enumerate(NIVELES)})
    lista = lista.sort_values(["orden", "participacion"], ascending=[True, False])
    st.dataframe(pd.DataFrame({"Jugador": lista["nombre"], "Nivel": lista["nivel"], "Nota": lista["nota"].map(numero),
                               "% de minutos": (lista["participacion"] * 100).map(lambda v: numero(v, 0, "%")), "Goles": lista["goles"].map(lambda v: numero(v, 0)),
                               "Edad": lista["edad"].map(lambda v: "–" if pd.isna(v) else str(int(v))), "Viene de": lista["club_origen"], "Categoría de origen": lista["origen"]}),
                 hide_index=True, height=35 * (len(lista) + 1) + 3,
                 column_config={"Jugador": st.column_config.TextColumn(pinned=True),
                                "Nivel": st.column_config.TextColumn(help=NIVELES_TEXTO + " Sin datos: la API no tiene su nota o sus minutos."),
                                "% de minutos": st.column_config.TextColumn(help="Parte de los minutos de su equipo que jugó. Raya: sin datos en la API.")})

    faltan = h["peor_cobertura_sm"]
    with st.container(border=True):
        st.header("Cómo leerlo")
        st.markdown("- En volantes y defensores la nota depende mucho de los minutos: un jugador flojo que jugó siempre puede quedar alto.\n"
                    "- Son pocos refuerzos: la diferencia con los otros clubes puede ser en parte casualidad.\n"
                    + (f"- A la API le falta cerca del {porcentaje(1 - faltan[0])} de los datos de San Martín {faltan[1]}. " if faltan else "- ")
                    + "«Sin datos» no quiere decir que no haya jugado.")
