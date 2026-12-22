"""Buscar candidatos por puesto, compararlos y ver su perfil."""
from html import escape

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from radar import config, informe
from pantallas.comun import (AZUL, AZUL_CLARO, GRAFITO, GRIS, LINEA, PAGINAS, PLURALES, ROJO, ROJO_MEDIO, barras, cargar, ejes, fila_datos,
                             limpiar, numero, porcentaje, tabla_notas)

PUESTOS = ["Defensor", "Mediocampista", "Delantero", "Arquero"]
ORDENES = {"Nota": "nota", "Minutos jugados": "participacion", "Goles": "goles"}
MEDIDAS = {"p_continuidad": "Continuidad", "p_goles": "Goles cada 90'", "p_equipo": "Equipo", "p_disciplina": "Disciplina"}
MEDIDAS_ARQUERO = {"p_continuidad": "Continuidad", "p_equipo": "Equipo"}
LEER_BARRAS = ("Cada barra dice a qué porcentaje de los de su puesto supera: 80% quiere decir que es mejor que 8 de cada 10. En disciplina, más alto es menos tarjetas. "
               "«Equipo» son los goles recibidos en defensores y arqueros, y la diferencia de gol en el resto.")


def pagina():
    datos, pases, _ = cargar()
    temporadas = sorted(datos["temporada"].unique(), reverse=True)

    # Filtros fijos al costado, como en cualquier herramienta de scouting. En el celular se abren con el botón de arriba.
    with st.sidebar:
        st.subheader("Filtros")
        puesto = st.segmented_control("Puesto", PUESTOS, default=PUESTOS[0], required=True, wrap=True, key="f_puesto", persist_state="session")
        temporada = st.segmented_control("Temporada", temporadas, default=temporadas[0], required=True, key="f_temporada", persist_state="session")
        edad_maxima = st.slider("Edad máxima", 20, 42, 30, key="f_edad", persist_state="session")
        orden = st.selectbox("Ordenar por", list(ORDENES), key="f_orden", persist_state="session")
        st.caption(f"No se muestran los de San Martín ni los que jugaron menos de {config.MINUTOS_MINIMOS} minutos.")

    d = datos[(datos["temporada"] == temporada) & (datos["posicion"] == puesto) & (datos["edad"] < edad_maxima + 1)
              & (datos["club_id"] != config.SAN_MARTIN) & (datos["dudoso"] == 0)]
    top = d.sort_values([ORDENES[orden], "minutos"], ascending=False).head(10)
    todos = datos[(datos["temporada"] == temporada) & (datos["posicion"] == puesto) & (datos["dudoso"] == 0)]

    st.title(f"{PLURALES[puesto].capitalize()}, {temporada}")
    st.markdown(f"**{len(d)}** de {edad_maxima} años o menos, ordenados por {orden.lower()}. "
                f"La nota cuenta cómo le fue en esa temporada, no cómo le va a ir.")
    st.caption("Puesto, temporada y edad se cambian en Filtros: la barra de la izquierda (en el celular, el botón » de arriba).")
    if top.empty:
        st.info("No hay jugadores con esos filtros. Probá subir la edad máxima en la barra de filtros.", icon=":material/search_off:")
        return

    izq, der = st.columns([7, 5], gap="medium")
    with izq:
        st.subheader("Los 10 primeros")
        tabla = pd.DataFrame({"Jugador": top["nombre"], "Nota": top["nota"], "Edad": top["edad"].astype(int),
                              "Minutos": (top["participacion"] * 100).round(), "Club": top["club"], "Año anterior": top["nota_anterior"],
                              "Goles": top["goles"]}).reset_index(drop=True)
        eleccion = st.dataframe(tabla_notas(tabla, ("Nota", "Año anterior")), hide_index=True, on_select="rerun", selection_mode="multi-row",
                                key=f"tabla-{puesto}-{temporada}-{edad_maxima}-{orden}",
                                column_config={"Jugador": st.column_config.TextColumn(pinned=True),
                                               "Nota": st.column_config.TextColumn(width="small", help="De 1 a 10, comparado con los de su puesto en esa temporada."),
                                               "Año anterior": st.column_config.TextColumn(width="small", help="Nota del año anterior. Raya: no jugó en la categoría o no hay datos."),
                                               "Edad": st.column_config.NumberColumn(width="small"),
                                               "Minutos": st.column_config.ProgressColumn(format="%d%%", min_value=0, max_value=100, color="#24456E", width="small",
                                                                                          help="Parte de los minutos de su equipo que jugó.")})
        st.caption("Tocá una fila para ver el perfil, o hasta tres para compararlos.")
    with der:
        mapa(todos, d, top)

    filas = eleccion.selection.rows
    st.divider()
    if len(filas) > 1:
        comparar(top.iloc[filas[:3]], len(filas) > 3)
    else:
        perfil(datos, pases, top.iloc[filas[0] if filas else 0])


def boton_lista(j, contenedor=st, clave_extra="", tipo="primary"):
    clave = (int(j["jugador_id"]), int(j["temporada"]))
    if clave in st.session_state.lista:
        contenedor.button("En la lista corta", icon=":material/check:", disabled=True, width="stretch", key=f"en-{clave}{clave_extra}")
        contenedor.page_link(PAGINAS["lista"], label=f"Ver la lista corta ({len(st.session_state.lista)})", icon=":material/list_alt:")
    elif contenedor.button("Agregar a la lista corta", type=tipo, icon=":material/add:", width="stretch", key=f"agregar-{clave}{clave_extra}"):
        st.session_state.lista[clave] = 0
        st.rerun()


def comparar(elegidos, sobran):
    st.header("Comparación")
    if sobran:
        st.caption("Se comparan los tres primeros que elegiste.")
    colores = [AZUL, AZUL_CLARO, GRIS]
    tabla = pd.DataFrame({"Jugador": elegidos["nombre"], "Club": elegidos["club"], "Nota": elegidos["nota"], "Año anterior": elegidos["nota_anterior"],
                          "Edad": elegidos["edad"].astype(int), "Minutos": (elegidos["participacion"] * 100).round(), "Goles": elegidos["goles"],
                          "Partidos": elegidos["partidos"]}).reset_index(drop=True)
    st.dataframe(tabla_notas(tabla, ("Nota", "Año anterior")), hide_index=True,
                 column_config={"Jugador": st.column_config.TextColumn(pinned=True),
                                "Minutos": st.column_config.ProgressColumn(format="%d%%", min_value=0, max_value=100, color="#24456E", width="small")})
    columnas = st.columns(len(elegidos))
    for col, (_, j) in zip(columnas, elegidos.iterrows()):
        boton_lista(j, col, clave_extra="-cmp", tipo="secondary")
    medidas = MEDIDAS_ARQUERO if elegidos.iloc[0]["posicion"] == "Arquero" else MEDIDAS
    with st.container(border=True, key="panel-buscar-1"):
        st.subheader("Percentiles en su puesto")
        barras(list(medidas.values()), [(f["nombre"], [float(f[m]) * 100 for m in medidas], c) for c, (_, f) in zip(colores, elegidos.iterrows())])
        st.caption(LEER_BARRAS)


def mapa(todos, candidatos, top):
    """Todos los del puesto: nota contra minutos. Los diez de la tabla en azul; San Martín en rojo y con otra forma."""
    en_top = candidatos["jugador_id"].isin(top["jugador_id"])
    propios = todos[todos["club_id"] == config.SAN_MARTIN]
    resto = todos[~todos["jugador_id"].isin(candidatos["jugador_id"]) & (todos["club_id"] != config.SAN_MARTIN)]
    fig = go.Figure()
    for grupo, forma, tam, color, nombre in ((resto, "circle", 6, "#CDD2DA", "Fuera de los filtros"), (candidatos[~en_top], "circle", 7, AZUL_CLARO, "Candidato"),
                                             (top, "diamond", 10, AZUL, "Los 10 de la tabla"), (propios, "square", 8, ROJO, "San Martín")):
        fig.add_scatter(x=grupo["nota"], y=grupo["participacion"] * 100, mode="markers", name=nombre, text=grupo["nombre"] + ", " + grupo["club"],
                        marker=dict(symbol=forma, size=tam, color=color, line=dict(width=1, color="#FFFFFF")),
                        hovertemplate="%{text}<br>Nota %{x:.1f}, %{y:.0f}% de minutos<extra></extra>")
    ejes(fig, "Nota", "% de minutos")
    fig.update_xaxes(range=[int(todos["nota"].min()) - 0.3, 10.2], dtick=1)
    fig.update_yaxes(range=[0, 105], ticksuffix="%")
    limpiar(fig, 360).update_layout(margin=dict(l=0, r=8, t=30, b=0))
    st.subheader(f"Mapa del puesto ({len(todos)})")
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    st.caption("Arriba a la derecha, los que jugaron mucho y bien. Pasá el mouse o el dedo por un punto para ver quién es.")


def percentiles(j):
    medidas = MEDIDAS_ARQUERO if j["posicion"] == "Arquero" else MEDIDAS
    barras(list(medidas.values()), [(j["nombre"], [float(j[m]) * 100 for m in medidas], AZUL)], leyenda=False)


def ubicacion(j, pares):
    """Dónde queda su nota entre todos los de su puesto y temporada. San Martín en rojo y más alto, él en azul."""
    propios = pares["club_id"] == config.SAN_MARTIN
    fig = go.Figure()
    for grupo, color, alto in ((pares[~propios], GRIS, 16), (pares[propios], ROJO, 26)):
        fig.add_scatter(x=grupo["nota"], y=[0] * len(grupo), mode="markers", text=grupo["nombre"],
                        marker=dict(symbol="line-ns", size=alto, line=dict(width=1.5, color=color)), opacity=0.6 if color == GRIS else 1,
                        hovertemplate="%{text}: %{x:.1f}<extra></extra>")
    fig.add_scatter(x=[j["nota"]], y=[0], mode="markers", hovertemplate=f"{j['nombre']}: %{{x:.1f}}<extra></extra>",
                    marker=dict(symbol="diamond", size=15, color=AZUL, line=dict(width=1.5, color="#FFFFFF")))
    fig.update_xaxes(range=[int(pares["nota"].min()) - 0.3, 10.2], dtick=1, showgrid=False, zeroline=False, showline=True, linecolor=LINEA,
                     tickfont=dict(color=GRAFITO, size=11), fixedrange=True)
    fig.update_yaxes(visible=False, fixedrange=True)
    limpiar(fig, 90).update_layout(margin=dict(l=8, r=8, t=4, b=20), showlegend=False)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    st.caption(f"Cada raya es un {j['posicion'].lower()} de {j['temporada']}. Las rojas y más altas son de San Martín; el rombo es {j['nombre']}.")


def perfil(datos, pases, j):
    pares = datos[(datos["temporada"] == j["temporada"]) & (datos["posicion"] == j["posicion"]) & (datos["dudoso"] == 0)]
    supera = int((pares["nota"] < j["nota"]).sum())

    izq, der = st.columns([3, 1], vertical_alignment="bottom")
    with izq:
        st.header(j["nombre"])
        st.html(f'<ul class="perfil-meta"><li><strong>{j["posicion"]}</strong></li><li>{escape(j["club"])}</li>'
                f'<li>{int(j["edad"])} años al cierre de {j["temporada"]}</li><li>{escape(str(j["nacionalidad"]))}</li></ul>')
    with der:
        boton_lista(j)
    fila_datos([(f"Nota {j['temporada']}", numero(j["nota"]), "De 1 a 10"),
                ("Mejor que", f"{supera} de {len(pares)}", f"{PLURALES[j['posicion']]} de {j['temporada']}"),
                ("Minutos jugados", porcentaje(j["participacion"]), f"{j['partidos']:.0f} partidos"),
                ("Goles", f"{j['goles']:.0f}", ""),
                ("Nota del año anterior", numero(j["nota_anterior"]), "" if pd.notna(j["nota_anterior"]) else "Sin nota en la categoría")])

    c1, c2 = st.columns(2, gap="medium")
    with c1.container(border=True, key="panel-buscar-2", height="stretch"):
        st.subheader("Percentiles en su puesto")
        percentiles(j)
        st.caption(LEER_BARRAS)
    with c2.container(border=True, key="panel-buscar-3", height="stretch"):
        st.subheader("Dónde queda su nota")
        ubicacion(j, pares)
        st.markdown("**:material/thumb_up: A favor**\n" + "\n".join(f"- {m}" for m in informe.motivos(j)))
        st.markdown("**:material/flag: Para revisar**\n" + "\n".join(
            f"- {a}" for a in informe.alertas(j, informe.clubes_recientes(j, pases), informe.esta_a_prestamo(j, pases))))

    with st.container(border=True, key="panel-buscar-4"):
        st.subheader(f"Contra los de San Martín en {j['temporada']}")
        propios = datos[(datos["club_id"] == config.SAN_MARTIN) & (datos["temporada"] == j["temporada"]) & (datos["posicion"] == j["posicion"])]
        propios = propios.sort_values("minutos", ascending=False)
        if propios.empty:
            st.info(f"San Martín no tuvo jugadores de este puesto con {config.MINUTOS_MINIMOS} minutos o más en esa temporada.")
            return
        if propios.iloc[0]["cobertura"] < 0.95:
            st.warning(f"A la API le faltan datos de San Martín en {j['temporada']}: sus jugadores pueden tener más minutos y goles de los que se ven.")
        clave = (int(j["jugador_id"]), int(j["temporada"]))
        elegidos = st.multiselect("Compararlo con", propios["nombre"], default=list(propios["nombre"][:1]), max_selections=2, key=f"vs-{clave}")
        medidas = MEDIDAS_ARQUERO if j["posicion"] == "Arquero" else MEDIDAS
        comparados = pd.concat([j.to_frame().T, propios[propios["nombre"].isin(elegidos)]])
        barras(list(medidas.values()), [(f"{f['nombre']} ({informe.coma(f['nota'])})", [float(f[m]) * 100 for m in medidas], c)
                                        for c, (_, f) in zip([AZUL, ROJO, ROJO_MEDIO], comparados.iterrows())])
        st.caption(LEER_BARRAS)
