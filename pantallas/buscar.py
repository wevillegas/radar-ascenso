"""Buscar candidatos por puesto, compararlos y ver su ficha."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from radar import config, informe
from pantallas.comun import GRAFITO, GRIS, LINEA, PIZARRA, PLURALES, ROJO, ROJO_MEDIO, TINTA, barras, cargar, limpiar, numero

PUESTOS = ["Defensor", "Mediocampista", "Delantero", "Arquero"]
ORDENES = {"Nota": "nota", "Minutos jugados": "participacion", "Goles": "goles"}
MEDIDAS = {"p_continuidad": "Continuidad", "p_goles": "Goles cada 90'", "p_equipo": "Equipo", "p_disciplina": "Disciplina"}
MEDIDAS_ARQUERO = {"p_continuidad": "Continuidad", "p_equipo": "Equipo"}
LEER_BARRAS = ("Cada barra dice a qué porcentaje de los de su puesto supera. En disciplina, más alto es menos tarjetas. "
               "«Equipo» son los goles recibidos en defensores y arqueros, y la diferencia de gol en el resto.")


def pagina():
    datos, pases, _ = cargar()
    temporadas = sorted(datos["temporada"].unique(), reverse=True)

    st.header("¿Qué puesto hay que reforzar?")
    with st.container(border=True):
        c1, c2 = st.columns([3, 2])
        puesto = c1.segmented_control("Puesto", PUESTOS, default=PUESTOS[0], required=True, wrap=True, key="f_puesto", persist_state="session")
        temporada = c2.segmented_control("Temporada", temporadas, default=temporadas[0], required=True, key="f_temporada", persist_state="session")
        c3, c4 = st.columns([3, 2])
        edad_maxima = c3.slider("Edad máxima", 20, 42, 30, key="f_edad", persist_state="session")
        orden = c4.selectbox("Ordenar por", list(ORDENES), key="f_orden", persist_state="session")

    d = datos[(datos["temporada"] == temporada) & (datos["posicion"] == puesto) & (datos["edad"] < edad_maxima + 1)
              & (datos["club_id"] != config.SAN_MARTIN) & (datos["dudoso"] == 0)]
    top = d.sort_values([ORDENES[orden], "minutos"], ascending=False).head(10).reset_index(drop=True)
    if top.empty:
        st.info("No hay jugadores con esos filtros. Probá subir la edad máxima.", icon=":material/search_off:")
        return

    st.subheader(f"Los {len(top)} primeros de {len(d)} {PLURALES[puesto]} de {temporada}")
    st.caption(f"La nota cuenta cómo le fue en la Primera Nacional {temporada}, no cómo le va a ir: en esta categoría la nota de un año casi no anticipa "
               "la del siguiente. Elegí una fila para ver la ficha, o hasta tres para compararlos.")
    tabla = pd.DataFrame({"Jugador": top["nombre"], "Nota": top["nota"].map(numero), "Año anterior": top["nota_anterior"].map(numero), "Club": top["club"],
                          "Edad": top["edad"].astype(int), "Minutos": (top["participacion"] * 100).round(), "Goles": top["goles"]})
    eleccion = st.dataframe(tabla, hide_index=True, on_select="rerun", selection_mode="multi-row",
                            key=f"tabla-{puesto}-{temporada}-{edad_maxima}-{orden}",
                            column_config={"Jugador": st.column_config.TextColumn(pinned=True),
                                           "Nota": st.column_config.TextColumn(width="small", help="De 1 a 10, comparado con los de su puesto en esa temporada."),
                                           "Año anterior": st.column_config.TextColumn(width="small", help="Nota del año anterior. Raya: no jugó en la categoría o no hay datos."),
                                           "Minutos": st.column_config.NumberColumn(format="%d%%", help="Parte de los minutos de su equipo que jugó.")})
    filas = eleccion.selection.rows
    if len(filas) > 1:
        comparar(top.iloc[filas[:3]], len(filas) > 3)
    else:
        ficha(datos, pases, top.iloc[filas[0] if filas else 0])


def boton_lista(j, contenedor=st, clave_extra="", tipo="primary"):
    clave = (int(j["jugador_id"]), int(j["temporada"]))
    if clave in st.session_state.lista:
        contenedor.button("En la lista corta", icon=":material/check:", disabled=True, width="stretch", key=f"en-{clave}{clave_extra}")
    elif contenedor.button("Agregar a la lista corta", type=tipo, icon=":material/add:", width="stretch", key=f"agregar-{clave}{clave_extra}"):
        st.session_state.lista[clave] = 0
        st.rerun()


def comparar(elegidos, sobran):
    st.subheader("Comparación")
    if sobran:
        st.caption("Se comparan los tres primeros que elegiste.")
    columnas = st.columns(len(elegidos))
    for col, (_, j) in zip(columnas, elegidos.iterrows()):
        with col.container(border=True):
            st.markdown(f"**{j['nombre']}**  \n{j['club']}, {int(j['edad'])} años")
            st.html(f'<div class="nota-chica"><span class="nota-valor">{informe.coma(j["nota"])}</span><span class="nota-pie">nota {j["temporada"]}<br>'
                    f'año anterior {numero(j["nota_anterior"])}</span></div>')
            st.markdown(f"Jugó el {j['participacion'] * 100:.0f}% de los minutos  \n{j['goles']:.0f} goles en {j['partidos']:.0f} partidos")
            boton_lista(j, clave_extra="-cmp", tipo="secondary")
    medidas = MEDIDAS_ARQUERO if elegidos.iloc[0]["posicion"] == "Arquero" else MEDIDAS
    st.markdown("**Qué compone la nota**")
    barras(list(medidas.values()), [(f["nombre"], [float(f[m]) * 100 for m in medidas], c)
                                    for c, (_, f) in zip([TINTA, PIZARRA, GRIS], elegidos.iterrows())])
    st.caption(LEER_BARRAS)


def ubicacion(j, pares):
    """Dónde queda su nota entre todos los de su puesto y temporada. San Martín en rojo, él en tinta."""
    propios = pares["club_id"] == config.SAN_MARTIN
    fig = go.Figure()
    # San Martín: rayas rojas y más altas, para que no dependa solo del color
    for grupo, color, alto in ((pares[~propios], GRIS, 18), (pares[propios], ROJO, 30)):
        fig.add_scatter(x=grupo["nota"], y=[0] * len(grupo), mode="markers", text=grupo["nombre"],
                        marker=dict(symbol="line-ns", size=alto, line=dict(width=2, color=color)), opacity=0.55 if color == GRIS else 1,
                        hovertemplate="%{text}: %{x:.1f}<extra></extra>")
    fig.add_scatter(x=[j["nota"]], y=[0], mode="markers", hovertemplate=f"{j['nombre']}: %{{x:.1f}}<extra></extra>",
                    marker=dict(symbol="diamond", size=16, color=TINTA, line=dict(width=2, color="#FFFFFF")))
    fig.update_xaxes(range=[0.8, 10.2], tickvals=list(range(1, 11)), showgrid=False, zeroline=False, showline=True, linecolor=LINEA,
                     tickfont=dict(color=GRAFITO, size=12), fixedrange=True)
    fig.update_yaxes(visible=False, fixedrange=True)
    limpiar(fig, 90).update_layout(margin=dict(l=8, r=8, t=8, b=0), showlegend=False)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    st.caption(f"Cada raya es un {j['posicion'].lower()} de {j['temporada']}. Las rojas y más altas son de San Martín; el rombo es {j['nombre']}.")


def ficha(datos, pases, j):
    pares = datos[(datos["temporada"] == j["temporada"]) & (datos["posicion"] == j["posicion"]) & (datos["dudoso"] == 0)]
    supera = int((pares["nota"] < j["nota"]).sum())

    with st.container(border=True):
        izq, der = st.columns([1, 3], gap="medium")
        izq.html(f'<div class="nota-bloque"><span class="nota-valor">{informe.coma(j["nota"])}</span>'
                 f'<span class="nota-pie">nota {j["temporada"]}, de 1 a 10</span></div>')
        with der:
            st.subheader(j["nombre"])
            st.markdown(f"{j['posicion']} en {j['club']}. {int(j['edad'])} años al cierre de {j['temporada']}. {j['nacionalidad']}.")
            st.markdown(f"Mejor nota que **{supera} de {len(pares)}** {PLURALES[j['posicion']]} de {j['temporada']}. "
                        f"Año anterior: **{numero(j['nota_anterior'])}**.")
            boton_lista(j, der.columns([1, 1])[0])
        ubicacion(j, pares)

    c1, c2 = st.columns(2, gap="medium")
    with c1.container(border=True):
        st.markdown("**:material/thumb_up: A favor**")
        st.markdown("\n".join(f"- {m}" for m in informe.motivos(j)))
    with c2.container(border=True):
        st.markdown("**:material/flag: Para revisar**")
        st.markdown("\n".join(f"- {a}" for a in informe.alertas(j, informe.clubes_recientes(j, pases), informe.esta_a_prestamo(j, pases))))

    st.markdown(f"#### Contra los de San Martín en {j['temporada']}")
    propios = datos[(datos["club_id"] == config.SAN_MARTIN) & (datos["temporada"] == j["temporada"]) & (datos["posicion"] == j["posicion"])]
    propios = propios.sort_values("minutos", ascending=False)
    if propios.empty:
        st.info("San Martín no tuvo jugadores de este puesto con 900 minutos o más en esa temporada.")
        return
    if propios.iloc[0]["cobertura"] < 0.95:
        st.warning(f"A la API le faltan datos de San Martín en {j['temporada']}: sus jugadores pueden tener más minutos y goles de los que se ven.")
    clave = (int(j["jugador_id"]), int(j["temporada"]))
    elegidos = st.multiselect("Compararlo con", propios["nombre"], default=list(propios["nombre"][:1]), max_selections=2, key=f"vs-{clave}")
    medidas = MEDIDAS_ARQUERO if j["posicion"] == "Arquero" else MEDIDAS
    comparados = pd.concat([j.to_frame().T, propios[propios["nombre"].isin(elegidos)]])
    barras(list(medidas.values()), [(f"{f['nombre']} ({informe.coma(f['nota'])})", [float(f[m]) * 100 for m in medidas], c)
                                    for c, (_, f) in zip([TINTA, ROJO, ROJO_MEDIO], comparados.iterrows())])
    st.caption(LEER_BARRAS)
