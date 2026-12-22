"""Cómo ficha San Martín frente a los otros clubes."""
import pandas as pd
import streamlit as st

from radar import config, informe
from pantallas.comun import barras, cargar, numero
from pantallas.comun import COLORES, GRIS
from radar.fichajes import NIVELES


def pagina():
    _, _, fichajes = cargar()
    st.header("Cómo ficha San Martín")
    st.write("Refuerzos de los mercados de verano de 2023 y 2024, comparados con los otros clubes de la Primera Nacional.")
    f = fichajes.copy()
    f["propio"] = f["club_id"] == config.SAN_MARTIN
    f["titular"] = f["participacion"] >= 0.5
    con_datos = f[f["participacion"].notna()]
    propios, resto = con_datos[con_datos["propio"]], con_datos[~con_datos["propio"]]
    c1, c2, c3 = st.columns(3)
    c1.metric("Refuerzos de San Martín", int(f["propio"].sum()), help="Incluye a los que figuran sin datos en la API.")
    c2.metric("Jugaron la mitad o más", f"{propios['titular'].mean() * 100:.0f}%", help=f"{propios['titular'].sum()} de {len(propios)} con datos.")
    c3.metric("En los otros clubes", f"{resto['titular'].mean() * 100:.0f}%", help=f"{resto['titular'].sum()} de {len(resto)} con datos.")

    st.markdown("**Nivel de los refuerzos con datos**")
    orden = NIVELES[:-1]
    partes = [(nombre, d[d["nivel"] != "Sin datos"]) for nombre, d in (("San Martín", propios), ("Otros clubes", resto))]
    barras(orden, [(nombre, [(d["nivel"] == n).mean() * 100 for n in orden], color) for (nombre, d), color in zip(partes, [COLORES[0], GRIS])], 330, "%", 100)

    st.markdown("**De dónde vienen**")
    origenes = ["Primera", "Primera Nacional", "Exterior", "Otras o sin identificar"]
    barras(origenes, [(nombre, [(d["origen"] == o).mean() * 100 for o in origenes], color)
                      for nombre, d, color in (("San Martín", f[f["propio"]], COLORES[0]), ("Otros clubes", f[~f["propio"]], GRIS))], 330, "%", 60)

    st.markdown("**A qué edad terminan jugando** (otros clubes, parte que jugó la mitad de los minutos o más)")
    tramos = pd.cut(resto["edad"], [0, 26, 29, 60], right=False, labels=["Menos de 26", "26 a 28", "29 o más"])
    por_edad = resto.groupby(tramos, observed=True)["titular"].mean() * 100
    barras(list(por_edad.index), [("Otros clubes", list(por_edad), GRIS)], 200, "%", 60)

    t = st.selectbox("Refuerzos de", sorted(f["temporada"].unique(), reverse=True))
    lista = f[f["propio"] & (f["temporada"] == t)].copy()
    lista["orden"] = lista["nivel"].map({n: i for i, n in enumerate(NIVELES)})
    lista = lista.sort_values(["orden", "participacion"], ascending=[True, False])
    st.dataframe(pd.DataFrame({"Jugador": lista["nombre"], "Nivel": lista["nivel"], "Nota": lista["nota"].map(numero),
                               "Minutos": (lista["participacion"] * 100).map(lambda v: numero(v, 0, "%")), "Goles": lista["goles"].map(lambda v: numero(v, 0)),
                               "Edad": lista["edad"].map(lambda v: "–" if pd.isna(v) else str(int(v))), "Viene de": lista["club_origen"], "Categoría de origen": lista["origen"]}),
                 hide_index=True, width="stretch", height=35 * (len(lista) + 1) + 3)
    st.subheader("Cómo leerlo")
    st.markdown("- **Muy bueno:** nota de 7,5 o más y la mitad de los minutos. **Bueno:** nota de 6,5 o más. **Promedio:** nota de 5 a 6,5. "
                "Los tres piden al menos el 35% de los minutos. **No funcionó:** el resto.\n"
                "- En volantes y defensores la nota depende mucho de los minutos: un jugador flojo que jugó siempre puede quedar alto.\n"
                "- Son pocos refuerzos: la diferencia con los otros clubes puede ser en parte casualidad.\n"
                "- A la API le falta cerca del 14% de los datos de San Martín 2023. «Sin datos» no quiere decir que no haya jugado.")
