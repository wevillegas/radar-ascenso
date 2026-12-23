"""Buscar candidatos por puesto, compararlos y ver su ficha de scouting."""
from html import escape

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from radar import config, evaluacion, informe
from pantallas.comun import (AZUL, AZUL_CLARO, GRAFITO, GRIS, LINEA, PAGINAS, PLURALES, ROJO, ROJO_MEDIO, barras, cargar, ejes, fila_datos,
                             enumerar, limpiar, numero, porcentaje, recomendacion, tabla)

PUESTOS = ["Defensor", "Mediocampista", "Delantero", "Arquero"]
ORDENES = ["Recomendación", "Minutos jugados", "Goles"]
MEDIDAS = {"p_continuidad": "Continuidad", "p_goles": "Goles cada 90'", "p_disciplina": "Pocas tarjetas"}
MEDIDAS_ARQUERO = {"p_continuidad": "Continuidad"}
LEER_BARRAS = ("Cada barra dice a qué parte de los de su puesto y temporada supera: 80% quiere decir que está mejor que 8 de cada 10. "
               "«Pocas tarjetas» más alto es menos tarjetas.")
# Eje vertical del mapa según el puesto: (columna, título, cantidad de decimales)
EJE_MAPA = {"Delantero": ("goles_90", "Goles cada 90 minutos", 2), "Mediocampista": ("goles_90", "Goles cada 90 minutos", 2),
            "Defensor": ("tarjetas_90", "Tarjetas cada 90 minutos", 2), "Arquero": ("gc_por_partido", "Goles recibidos por partido (equipo)", 2)}
QUE_MIRAR = {
    "Delantero": "Movimientos sin pelota, definición con las dos piernas, juego aéreo y si presiona la salida rival.",
    "Mediocampista": "Pases, recuperaciones y lectura del juego: la fuente no trae ninguno de esos datos.",
    "Defensor": "Quites, juego aéreo, velocidad para cerrar y salida con la pelota.",
    "Arquero": "Atajadas, salidas y juego con los pies. Los goles recibidos son del equipo, no solo suyos.",
}


def pagina():
    datos, pases, fichajes = cargar()
    temporadas = sorted(datos["temporada"].unique(), reverse=True)

    # Filtros fijos al costado, como en cualquier herramienta de scouting. En el celular se abren con el botón de arriba.
    with st.sidebar:
        st.subheader("Filtros")
        puesto = st.segmented_control("Puesto", PUESTOS, default=PUESTOS[0], required=True, wrap=True, key="f_puesto", persist_state="session")
        temporada = st.segmented_control("Temporada", temporadas, default=temporadas[0], required=True, key="f_temporada", persist_state="session")
        edad_maxima = st.slider("Edad máxima", 20, 42, 30, key="f_edad", persist_state="session")
        orden = st.selectbox("Ordenar por", ORDENES, key="f_orden2", persist_state="session")
        st.caption(f"No se muestran los de San Martín ni los que jugaron menos de {config.MINUTOS_MINIMOS} minutos.")

    todos = datos[(datos["temporada"] == temporada) & (datos["posicion"] == puesto)]
    d = todos[(todos["edad"] < edad_maxima + 1) & (todos["club_id"] != config.SAN_MARTIN)]
    top = ordenar(d, orden, puesto).head(10)

    st.title(f"{PLURALES[puesto].capitalize()}, {temporada}")
    st.markdown(f"**{len(d)}** de {edad_maxima} años o menos. Los datos cuentan cómo le fue en esa temporada, no cómo le va a ir.")
    st.caption("Puesto, temporada y edad se cambian en Filtros: la barra de la izquierda (en el celular, el botón » de arriba).")
    if top.empty:
        st.info("No hay jugadores con esos filtros. Probá subir la edad máxima en la barra de filtros.", icon=":material/search_off:")
        return

    izq, der = st.columns([7, 5], gap="medium")
    with izq:
        st.subheader("Los 10 primeros")
        eleccion = st.dataframe(tabla(cuadro(top)), hide_index=True, on_select="rerun", selection_mode="multi-row",
                                key=f"tabla-{puesto}-{temporada}-{edad_maxima}-{orden}", column_config=COLUMNAS)
        st.caption("Tocá una fila para ver la ficha, o hasta tres para compararlos. Los que dicen «Faltan datos» pueden ser buenos: "
                   "sus números no alcanzan para decidir.")
    with der:
        mapa(todos, d, top, puesto)

    filas = eleccion.selection.rows
    st.divider()
    if len(filas) > 1:
        comparar(top.iloc[filas[:3]], len(filas) > 3)
    else:
        ficha(datos, pases, fichajes, top.iloc[filas[0] if filas else 0])


def ordenar(d, orden, puesto):
    """Por recomendación y después goles (delanteros) o minutos (el resto). Las otras opciones ordenan por una sola cosa."""
    if orden == "Goles":
        return d.sort_values(["goles", "minutos"], ascending=False)
    if orden == "Minutos jugados":
        return d.sort_values(["participacion", "goles"], ascending=False)
    segundo = "goles" if puesto == "Delantero" else "participacion"
    rango = d["recomendacion"].map({r: i for i, r in enumerate(evaluacion.RECOMENDACIONES)})
    return d.assign(_rango=rango).sort_values(["_rango", segundo, "minutos"], ascending=[True, False, False])


def cuadro(j):
    return pd.DataFrame({"Jugador": j["nombre"], "Recomendación": j["recomendacion"], "Edad": j["edad"].astype(int),
                         "Minutos": (j["participacion"] * 100).round(), "Goles": j["goles"].astype("Int64"), "Tarjetas": (j["amarillas"] + j["rojas"]).astype("Int64"),
                         "Club": j["club"], "Minutos año anterior": j["minutos_anterior"].map(porcentaje)}).reset_index(drop=True)


COLUMNAS = {"Jugador": st.column_config.TextColumn(),
            "Recomendación": st.column_config.TextColumn(help="Ir a verlo primero: jugó el 65% o más, sin exceso de tarjetas y, si es delantero, "
                                                              "con goles. Faltan datos: la API tiene errores o huecos en su club."),
            "Edad": st.column_config.NumberColumn(width="small"),
            "Minutos": st.column_config.ProgressColumn(format="%d%%", min_value=0, max_value=100, color="#24456E", width="small",
                                                       help="Parte de los minutos de su equipo que jugó."),
            "Tarjetas": st.column_config.NumberColumn(width="small", help="Amarillas más rojas."),
            "Minutos año anterior": st.column_config.TextColumn(help="Parte de los minutos que jugó el año anterior en la categoría. Raya: no jugó o no hay datos.")}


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
    st.dataframe(tabla(cuadro(elegidos)), hide_index=True, column_config=COLUMNAS)
    for col, (_, j) in zip(st.columns(len(elegidos)), elegidos.iterrows()):
        boton_lista(j, col, clave_extra="-cmp", tipo="secondary")
    medidas = MEDIDAS_ARQUERO if elegidos.iloc[0]["posicion"] == "Arquero" else MEDIDAS
    with st.container(border=True, key="panel-buscar-comparar"):
        st.subheader("Contra los de su puesto")
        barras(list(medidas.values()), [(f["nombre"], [float(f[m]) * 100 for m in medidas], c)
                                        for c, (_, f) in zip([AZUL, AZUL_CLARO, GRIS], elegidos.iterrows())])
        st.caption(LEER_BARRAS)


def mapa(todos, candidatos, top, puesto):
    """Todos los del puesto: minutos contra lo que más importa en ese puesto. Los diez de la tabla en azul; San Martín en rojo y con otra forma."""
    columna, titulo, dec = EJE_MAPA[puesto]
    en_top = candidatos["jugador_id"].isin(top["jugador_id"])
    propios = todos[todos["club_id"] == config.SAN_MARTIN]
    resto = todos[~todos["jugador_id"].isin(candidatos["jugador_id"]) & (todos["club_id"] != config.SAN_MARTIN)]
    fig = go.Figure()
    for grupo, forma, tam, color, nombre in ((resto, "circle", 6, "#CDD2DA", "Fuera de los filtros"), (candidatos[~en_top], "circle", 7, AZUL_CLARO, "Candidato"),
                                             (top, "diamond", 10, AZUL, "Los 10 de la tabla"), (propios, "square", 8, ROJO, "San Martín")):
        fig.add_scatter(x=grupo["participacion"] * 100, y=grupo[columna], mode="markers", name=nombre, text=grupo["nombre"] + ", " + grupo["club"],
                        marker=dict(symbol=forma, size=tam, color=color, line=dict(width=1, color="#FFFFFF")),
                        hovertemplate="%{text}<br>%{x:.0f}% de minutos, %{y:." + str(dec) + "f}<extra></extra>")
    ejes(fig, "% de minutos jugados", titulo)
    fig.update_xaxes(range=[0, 103], ticksuffix="%")
    limpiar(fig, 360).update_layout(margin=dict(l=0, r=8, t=30, b=0))
    st.subheader(f"Mapa del puesto ({len(todos)})")
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    lectura = {"Defensor": "Abajo a la derecha, los que jugaron mucho con pocas tarjetas.",
               "Arquero": "Abajo a la derecha, los que jugaron mucho en equipos a los que les hicieron pocos goles."}
    st.caption(lectura.get(puesto, "Arriba a la derecha, los que jugaron mucho y convierten seguido.")
               + " Pasá el mouse o el dedo por un punto para ver quién es.")


def minutos_del_puesto(j, pares):
    """Dónde quedan sus minutos entre todos los de su puesto y temporada. San Martín en rojo y más alto, él en azul."""
    propios = pares["club_id"] == config.SAN_MARTIN
    fig = go.Figure()
    for grupo, color, alto in ((pares[~propios], GRIS, 16), (pares[propios], ROJO, 26)):
        fig.add_scatter(x=grupo["participacion"] * 100, y=[0] * len(grupo), mode="markers", text=grupo["nombre"],
                        marker=dict(symbol="line-ns", size=alto, line=dict(width=1.5, color=color)), opacity=0.6 if color == GRIS else 1,
                        hovertemplate="%{text}: %{x:.0f}%<extra></extra>")
    fig.add_scatter(x=[j["participacion"] * 100], y=[0], mode="markers", hovertemplate=f"{j['nombre']}: %{{x:.0f}}%<extra></extra>",
                    marker=dict(symbol="diamond", size=15, color=AZUL, line=dict(width=1.5, color="#FFFFFF")))
    fig.add_vline(x=evaluacion.MINUTOS_TITULAR * 100, line=dict(color=GRAFITO, dash="dot", width=1))
    fig.update_xaxes(range=[0, 103], ticksuffix="%", showgrid=False, zeroline=False, showline=True, linecolor=LINEA,
                     tickfont=dict(color=GRAFITO, size=11), fixedrange=True)
    fig.update_yaxes(visible=False, fixedrange=True)
    limpiar(fig, 90).update_layout(margin=dict(l=8, r=8, t=4, b=20), showlegend=False)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    st.caption(f"Cada raya es un {j['posicion'].lower()} de {j['temporada']} según sus minutos; las rojas y más altas son de San Martín y el rombo es él. "
               f"La línea punteada marca el {evaluacion.MINUTOS_TITULAR * 100:.0f}%.")


def que_hizo(j):
    tarjetas = f"{j['amarillas']:.0f} amarillas y {j['rojas']:.0f} rojas"
    if j["posicion"] == "Delantero":
        parte = j["goles_club"] / j["goles_equipo"] if j["goles_equipo"] else float("nan")
        st.markdown(f"Hizo **{j['goles']:.0f} goles**, {numero(j['goles_90'], 2)} cada 90 minutos. "
                    f"En {j['club']} metió {j['goles_club']:.0f} de los {j['goles_equipo']:.0f} goles del equipo (**{porcentaje(parte)}**).")
    elif j["posicion"] == "Mediocampista":
        st.markdown(f"Hizo **{j['goles']:.0f} goles** ({numero(j['goles_90'], 2)} cada 90 minutos) y recibió **{tarjetas}**.")
    elif j["posicion"] == "Defensor":
        st.markdown(f"Recibió **{tarjetas}**. No hay datos de quites, despejes ni duelos: cómo defiende hay que verlo en la cancha.")
    else:
        st.markdown(f"Su equipo recibió **{numero(j['gc_por_partido'], 2)} goles por partido**. Es un dato del equipo, no solo suyo: "
                    "no hay datos de atajadas.")
    medidas = {k: v for k, v in MEDIDAS.items() if k != "p_continuidad"}
    if j["posicion"] == "Defensor":
        medidas = {"p_disciplina": MEDIDAS["p_disciplina"]}
    if j["posicion"] != "Arquero":
        barras(list(medidas.values()), [(j["nombre"], [float(j[m]) * 100 for m in medidas], AZUL)], leyenda=False)
        st.caption("A qué parte de los de su puesto y temporada supera.")


def casos(j, fichajes):
    c = evaluacion.casos_parecidos(fichajes)
    suyo = evaluacion.tramo_anterior(j["participacion"])
    fila = c.loc[suyo]
    st.markdown(f"Entre los refuerzos de los mercados de {enumerar(evaluacion.mercados_casos(fichajes))} que venían de jugar "
                f"**{suyo.lower()} de los minutos** en la categoría, "
                f"**{fila['jugaron']:.0f} de {fila['casos']:.0f} ({porcentaje(fila['parte'])})** jugaron la mitad o más en su club nuevo.")
    barras([f"{t} ({n:.0f})" for t, n in zip(c.index, c["casos"])],
           [("Jugaron la mitad o más", list(c["parte"] * 100), [AZUL if t == suyo else GRIS for t in c.index])], leyenda=False)
    st.caption("Habla de un grupo, no es la probabilidad de este jugador. Mide si jugaron, no si jugaron bien. "
               "Entre paréntesis, la cantidad de casos. En azul, el grupo en el que entraría él.")


def ficha(datos, pases, fichajes, j):
    pares = datos[(datos["temporada"] == j["temporada"]) & (datos["posicion"] == j["posicion"])]
    _, motivos, titulo = recomendacion(j)

    izq, der = st.columns([3, 1], vertical_alignment="bottom")
    with izq:
        st.header(j["nombre"])
        st.html(f'<ul class="perfil-meta"><li><strong>{j["posicion"]}</strong></li><li>{escape(j["club"])}</li>'
                f'<li>{int(j["edad"])} años al cierre de {j["temporada"]}</li><li>{escape(str(j["nacionalidad"]))}</li></ul>')
    with der:
        boton_lista(j)

    with st.container(border=True, key="panel-buscar-recomendacion"):
        st.subheader(titulo)
        st.markdown("\n".join(f"- {m}" for m in motivos))

    fila_datos([("Minutos jugados", porcentaje(j["participacion"]), f"{j['partidos']:.0f} partidos, {j['titular']:.0f} de titular"),
                ("Goles", f"{j['goles']:.0f}", f"{numero(j['goles_90'], 2)} cada 90'"),
                ("Tarjetas", f"{j['amarillas'] + j['rojas']:.0f}", f"{j['amarillas']:.0f} amarillas, {j['rojas']:.0f} rojas"),
                ("Minutos del año anterior", porcentaje(j["minutos_anterior"]), "" if pd.notna(j["minutos_anterior"]) else "No jugó en la categoría o no hay datos")])

    c1, c2 = st.columns(2, gap="medium")
    with c1.container(border=True, height="stretch", key="panel-buscar-hizo"):
        st.subheader("¿Qué hizo?")
        que_hizo(j)
    with c2.container(border=True, height="stretch", key="panel-buscar-titular"):
        st.subheader("¿Fue titular?")
        st.markdown(f"Jugó el **{porcentaje(j['participacion'])} de los minutos** de su equipo: {j['partidos']:.0f} partidos, "
                    f"{j['titular']:.0f} de titular. Supera en continuidad al {porcentaje(j['p_continuidad'])} de los de su puesto.")
        minutos_del_puesto(j, pares)
    c3, c4 = st.columns(2, gap="medium")
    with c3.container(border=True, height="stretch", key="panel-buscar-casos"):
        st.subheader("¿Qué pasó con casos parecidos?")
        casos(j, fichajes)
    with c4.container(border=True, height="stretch", key="panel-buscar-falta"):
        st.subheader("¿Qué falta saber?")
        st.markdown(f"- **En la cancha:** {QUE_MIRAR[j['posicion']]}\n"
                    "- **Estado físico:** lesiones y cómo llega; no está en los datos.\n"
                    "- **Costo:** sueldo, valor del pase y quién es el dueño.")

    with st.container(border=True, key="panel-buscar-sm"):
        st.subheader(f"Contra los de San Martín en {j['temporada']}")
        propios = datos[(datos["club_id"] == config.SAN_MARTIN) & (datos["temporada"] == j["temporada"]) & (datos["posicion"] == j["posicion"])]
        propios = propios.sort_values("minutos", ascending=False)
        if propios.empty:
            st.info(f"San Martín no tuvo jugadores de este puesto con {config.MINUTOS_MINIMOS} minutos o más en esa temporada.")
        else:
            if propios.iloc[0]["cobertura"] < evaluacion.COBERTURA_MINIMA:
                st.warning(f"A la API le faltan datos de San Martín en {j['temporada']}: sus jugadores pueden tener más minutos y goles de los que se ven.")
            clave = (int(j["jugador_id"]), int(j["temporada"]))
            elegidos = st.multiselect("Compararlo con", propios["nombre"], default=list(propios["nombre"][:1]), max_selections=2, key=f"vs-{clave}")
            medidas = MEDIDAS_ARQUERO if j["posicion"] == "Arquero" else MEDIDAS
            comparados = pd.concat([j.to_frame().T, propios[propios["nombre"].isin(elegidos)]])
            barras(list(medidas.values()), [(f["nombre"], [float(f[m]) * 100 for m in medidas], c)
                                            for c, (_, f) in zip([AZUL, ROJO, ROJO_MEDIO], comparados.iterrows())])
            st.caption(LEER_BARRAS)

    with st.container(border=True, key="panel-buscar-avisos"):
        st.subheader(":material/flag: Avisos")
        st.markdown("\n".join(f"- {a}" for a in informe.avisos(j, informe.clubes_recientes(j, pases), informe.esta_a_prestamo(j, pases))))
        st.caption("Los avisos no cambian la recomendación: son cosas para tener en cuenta antes de avanzar.")
