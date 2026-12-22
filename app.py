"""Radar del Ascenso: a quién fichar, para San Martín de Tucumán.

Uso:  streamlit run app.py
"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from radar import config, informe
from radar.carga import motor
from radar.fichajes import NIVELES

COLORES = ["#257de0", "#f47230", "#00b894"]
GRIS = "#b9b5b0"
PUESTOS = ["Defensor", "Mediocampista", "Delantero", "Arquero"]

st.set_page_config(page_title="Radar del Ascenso", page_icon="⚽", layout="wide")


@st.cache_data(ttl=3600)
def cargar():
    engine = motor()
    jugadores = pd.read_sql("SELECT v.*, n.nota, n.p_goles, n.p_continuidad, n.p_equipo, n.p_disciplina, n.dudoso FROM v_jugador_temporada v "
                            "JOIN nota n ON n.jugador_id = v.jugador_id AND n.temporada = v.temporada", engine)
    pases = pd.read_sql("SELECT * FROM pase ORDER BY fecha, pase_id", engine)
    fichajes = pd.read_sql("SELECT f.*, c.nombre AS club FROM fichaje f JOIN club c ON c.club_id = f.club_id", engine)
    return informe.completar(jugadores), pases, fichajes


try:
    datos, pases, fichajes = cargar()
except Exception as error:
    st.error("No pude leer la base de datos. Ejecutá primero `python -m radar`.")
    st.caption(str(error)[:300])
    st.stop()

if "lista" not in st.session_state:
    st.session_state.lista = {}      # clave: (jugador_id, temporada)  valor: sueldo estimado


def numero(valor, decimales=1, sufijo=""):
    return "–" if pd.isna(valor) else informe.coma(valor, decimales) + sufijo


def limpiar(fig, alto):
    fig.update_layout(height=alto, margin=dict(l=0, r=30, t=10, b=0), plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                      font=dict(size=14, color="#1F1D1B"), legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, traceorder="normal"),
                      bargap=0.35, bargroupgap=0.12)
    return fig


def barras(categorias, series, alto, sufijo="", maximo=105):
    """Barras horizontales. series: lista de (nombre, valores, color)."""
    fig = go.Figure()
    for nombre, valores, color in series:
        fig.add_bar(name=nombre, y=categorias, x=valores, orientation="h", marker=dict(color=color, cornerradius=4),
                    text=[f"{v:.0f}{sufijo}" for v in valores], textposition="outside", cliponaxis=False,
                    hovertemplate="%{y}: %{text}<extra>" + nombre + "</extra>")
    fig.update_xaxes(range=[0, maximo], visible=False)
    fig.update_yaxes(autorange="reversed")
    st.plotly_chart(limpiar(fig, alto), width="stretch", config={"displayModeBar": False})


def pagina_buscar():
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
    ficha(top.iloc[filas[0] if filas else 0])


def ficha(j):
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


def pagina_lista():
    st.header("Lista corta y presupuesto")
    if not st.session_state.lista:
        st.info("Todavía no agregaste a nadie. Buscá un puesto, elegí un jugador y tocá «Agregar a la lista corta».")
        return
    presupuesto = st.number_input("Presupuesto mensual para refuerzos ($)", min_value=0, value=st.session_state.get("presupuesto", 20_000_000), step=1_000_000,
                                  help="El valor inicial es un ejemplo. Poné el que corresponda.")
    st.session_state.presupuesto = presupuesto
    st.caption(f"Los sueldos no son públicos: cargá tu estimación. El básico de AFA para la categoría en 2026 es {informe.pesos(config.SUELDO_MINIMO)}.")
    filas = []
    for clave, sueldo in list(st.session_state.lista.items()):
        j = datos[(datos["jugador_id"] == clave[0]) & (datos["temporada"] == clave[1])].iloc[0]
        c1, c2, c3 = st.columns([3, 2, 1], vertical_alignment="bottom")
        c1.markdown(f"**{j['nombre']}**  \n{j['posicion']} · {j['club']} {clave[1]} · {int(j['edad'])} años · nota {informe.coma(j['nota'])}")
        sueldo = c2.number_input("Sueldo mensual estimado ($)", min_value=0, value=sueldo, step=100_000, key=f"sueldo-{clave}")
        if c3.button("Quitar", key=f"quitar-{clave}", width="stretch"):
            del st.session_state.lista[clave]
            st.rerun()
        st.session_state.lista[clave] = sueldo
        por_partido = sueldo * 12 / j["partidos"]
        if sueldo:
            c1.caption(f"Si repite los {j['partidos']} partidos de {clave[1]}, cada uno costaría {informe.pesos(por_partido)}.")
        filas.append({"Jugador": j["nombre"], "Puesto": j["posicion"], "Club": j["club"], "Temporada": clave[1], "Edad": int(j["edad"]), "Nota": j["nota"],
                      "Sueldo mensual estimado": sueldo, "Costo por partido": round(por_partido)})
    st.divider()
    sueldos = [f["Sueldo mensual estimado"] for f in filas]
    total, sin_sueldo = sum(sueldos), sueldos.count(0)
    c1, c2, c3 = st.columns(3)
    c1.metric("Total mensual", informe.pesos(total))
    c2.metric("Presupuesto", informe.pesos(presupuesto))
    c3.metric("Te sobra" if total <= presupuesto else "Te pasás por", informe.pesos(abs(presupuesto - total)))
    if total > presupuesto:
        st.error("La lista supera el presupuesto.")
    if sin_sueldo:
        st.warning(f"Falta cargar el sueldo de {sin_sueldo} {'jugador' if sin_sueldo == 1 else 'jugadores'}: el total está incompleto.")
    st.download_button("Descargar la lista (CSV)", pd.DataFrame(filas).to_csv(index=False).encode("utf-8-sig"), "lista_corta.csv", "text/csv")


def pagina_fichajes():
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


st.title("Radar del Ascenso")
st.caption("A quién fichar en la Primera Nacional, pensado para San Martín de Tucumán. Datos de 2023 y 2024.")
cantidad = len(st.session_state.lista)
nav = st.navigation([st.Page(pagina_buscar, title="Buscar", icon="🔎", default=True),
                     st.Page(pagina_lista, title=f"Lista corta ({cantidad})" if cantidad else "Lista corta", icon="📋", url_path="lista"),
                     st.Page(pagina_fichajes, title="Fichajes de San Martín", icon="📊", url_path="fichajes")])
nav.run()
