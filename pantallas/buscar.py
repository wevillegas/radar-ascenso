"""Buscar candidatos por puesto y ver su ficha."""
import pandas as pd
import streamlit as st

from radar import config, informe
from pantallas.comun import barras, cargar, numero
from pantallas.comun import COLORES

PUESTOS = ["Defensor", "Mediocampista", "Delantero", "Arquero"]


def pagina():
    datos, pases, _ = cargar()
    st.header("¿Qué puesto hay que reforzar?")
    c1, c2, c3, c4 = st.columns([1.2, 1, 1, 1.2])
    puesto = c1.selectbox("Puesto", PUESTOS)
    temporada = c2.selectbox("Temporada", sorted(datos["temporada"].unique(), reverse=True))
    edad_maxima = c3.slider("Edad máxima", 20, 42, 30)
    orden = c4.selectbox("Ordenar por", ["Nota", "Minutos jugados", "Goles"])

    d = datos[(datos["temporada"] == temporada) & (datos["posicion"] == puesto) & (datos["edad"] < edad_maxima + 1)
              & (datos["club_id"] != config.SAN_MARTIN) & (datos["dudoso"] == 0)]
    columna = {"Nota": "nota", "Minutos jugados": "participacion", "Goles": "goles"}[orden]
    top = d.sort_values([columna, "minutos"], ascending=False).head(10).reset_index(drop=True)
    if top.empty:
        st.info("No hay jugadores con esos filtros. Probá subir la edad máxima.")
        return

    st.subheader(f"{len(top)} candidatos de {len(d)} jugadores")
    st.caption(f"La nota cuenta cómo le fue en la Primera Nacional {temporada}. No garantiza cómo le va a ir: en esta categoría, la nota de un año casi no anticipa "
               "la del siguiente. Tocá la casilla de una fila para ver la ficha.")
    tabla = pd.DataFrame({"Jugador": top["nombre"], "Club": top["club"], "Edad": top["edad"].astype(int), "Nota": top["nota"], "Año anterior": top["nota_anterior"].map(numero),
                          "Minutos": (top["participacion"] * 100).round(), "Goles": top["goles"]})
    eleccion = st.dataframe(tabla, hide_index=True, width="stretch", on_select="rerun", selection_mode="single-row",
                            key=f"tabla-{puesto}-{temporada}-{edad_maxima}-{orden}",
                            column_config={"Nota": st.column_config.ProgressColumn(min_value=1, max_value=10, format="%.1f", help="De 1 a 10, comparado con los de su puesto en esa temporada."),
                                           "Año anterior": st.column_config.TextColumn(help="Nota del año anterior. Raya: no jugó en la categoría o no hay datos."),
                                           "Minutos": st.column_config.NumberColumn(format="%d%%", help="Parte de los minutos de su equipo que jugó.")})
    filas = eleccion.selection.rows
    ficha(datos, pases, top.iloc[filas[0] if filas else 0])


def ficha(datos, pases, j):
    st.divider()
    izq, der = st.columns([3, 1], vertical_alignment="bottom")
    izq.subheader(f"{j['nombre']} · {informe.coma(j['nota'])}")
    izq.caption(f"{j['posicion']} · {j['club']} · {int(j['edad'])} años al cierre de {j['temporada']} · {j['nacionalidad']}")
    clave = (int(j["jugador_id"]), int(j["temporada"]))
    if clave in st.session_state.lista:
        der.button("Ya está en la lista corta", disabled=True, width="stretch")
    elif der.button("Agregar a la lista corta", type="primary", width="stretch"):
        st.session_state.lista[clave] = 0
        st.rerun()

    c1, c2 = st.columns(2)
    c1.markdown("**A favor**\n\n" + "\n".join(f"- {m}" for m in informe.motivos(j)))
    c2.markdown("**Para revisar**\n\n" + "\n".join(f"- {a}" for a in informe.alertas(j, informe.clubes_recientes(j, pases), informe.esta_a_prestamo(j, pases))))

    st.markdown(f"**Contra los de San Martín en {j['temporada']}**")
    propios = datos[(datos["club_id"] == config.SAN_MARTIN) & (datos["temporada"] == j["temporada"]) & (datos["posicion"] == j["posicion"])]
    propios = propios.sort_values("minutos", ascending=False)
    if propios.empty:
        st.info("San Martín no tuvo jugadores de este puesto con 900 minutos o más en esa temporada.")
        return
    if propios.iloc[0]["cobertura"] < 0.95:
        st.warning(f"A la API le faltan datos de San Martín en {j['temporada']}: sus jugadores pueden tener más minutos y goles de los que se ven.")
    elegidos = st.multiselect("Compararlo con", propios["nombre"], default=list(propios["nombre"][:1]), max_selections=2, key=f"vs-{clave}")
    medidas = {"p_continuidad": "Continuidad", "p_goles": "Goles cada 90'", "p_equipo": "Equipo", "p_disciplina": "Disciplina"}
    if j["posicion"] == "Arquero":
        medidas = {"p_continuidad": "Continuidad", "p_equipo": "Equipo"}
    comparados = pd.concat([j.to_frame().T, propios[propios["nombre"].isin(elegidos)]])
    barras(list(medidas.values()), [(f"{f['nombre']} ({informe.coma(f['nota'])})", [float(f[m]) * 100 for m in medidas], c) for c, (_, f) in zip(COLORES, comparados.iterrows())],
           90 + 70 * len(medidas))
    st.caption("Cada barra dice a qué porcentaje supera. En disciplina, más alto es menos tarjetas. «Equipo» son los goles recibidos en defensores y arqueros, "
               "y la diferencia de gol en el resto.")
