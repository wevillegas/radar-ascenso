"""Radar del Ascenso: buscador de jugadores para San Martín de Tucumán.

Uso:  streamlit run app.py
"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from radar import config, informe
from radar.carga import motor
from radar.modelo import evaluar

COLORES = ["#257de0", "#f47230", "#00b894"]
GRIS = "#b9b5b0"

st.set_page_config(page_title="Radar del Ascenso", page_icon="⚽", layout="wide")


@st.cache_data(ttl=3600)
def cargar():
    engine = motor()
    jugadores = pd.read_sql("SELECT v.*, p.a_prestamo, p.puntaje, p.proyeccion, p.destino FROM v_jugador_temporada v "
                            "LEFT JOIN proyeccion p ON p.jugador_id = v.jugador_id AND p.temporada = v.temporada", engine)
    pases = pd.read_sql("SELECT * FROM pase ORDER BY fecha, pase_id", engine)
    return informe.completar(jugadores), pases


try:
    datos, pases = cargar()
except Exception as error:
    st.error("No pude leer la base de datos. Ejecutá primero `python -m radar.carga` y después `python -m radar.modelo`.")
    st.caption(str(error)[:300])
    st.stop()

if "lista" not in st.session_state:
    st.session_state.lista = {}      # clave: (jugador_id, temporada)  valor: sueldo estimado


def limpiar(fig, alto):
    fig.update_layout(height=alto, margin=dict(l=0, r=30, t=10, b=0), plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                      font=dict(size=14, color="#1F1D1B"), legend=dict(orientation="h", y=1.12, x=0, traceorder="normal"), bargap=0.35, bargroupgap=0.12)
    return fig


def grafico_comparar(jugadores):
    medidas = {"pct_participacion": "Minutos jugados", "pct_goles": "Goles cada 90'", "pct_disciplina": "Disciplina"}
    if jugadores.iloc[0]["posicion"] == "Arquero":
        medidas.pop("pct_goles")
    fig = go.Figure()
    for color, (_, j) in zip(COLORES, jugadores.iterrows()):
        valores = [round(j[m]) for m in medidas]
        fig.add_bar(name=j["nombre"], y=list(medidas.values()), x=valores, orientation="h", marker=dict(color=color, cornerradius=4),
                    text=valores, textposition="outside", cliponaxis=False,
                    hovertemplate="%{y}: supera al %{x}% de su puesto<extra>" + j["nombre"] + "</extra>")
    fig.update_xaxes(range=[0, 105], showgrid=True, gridcolor="#ECEAE6", tickvals=[0, 25, 50, 75, 100])
    fig.update_yaxes(autorange="reversed")
    return limpiar(fig, 130 + 75 * len(medidas))


def pagina_buscar():
    st.header("¿Qué puesto hay que reforzar?")
    c1, c2, c3, c4 = st.columns([1.2, 1, 1, 1.2])
    puesto = c1.selectbox("Puesto", ["Defensor", "Mediocampista", "Delantero", "Arquero"])
    temporada = c2.selectbox("Temporada", sorted(datos["temporada"].unique(), reverse=True))
    edad_maxima = c3.slider("Edad máxima", 20, 40, 27)
    orden = c4.selectbox("Ordenar por", ["Proyección", "Minutos jugados", "Goles cada 90'"],
                         help="Proyección es lo único que está probado contra lo que pasó después. Los otros dos describen la temporada.")
    prestados = st.checkbox("Incluir jugadores que están a préstamo", value=False)

    d = datos[(datos["temporada"] == temporada) & (datos["posicion"] == puesto) & (datos["edad"] < edad_maxima + 1)
              & (datos["club_id"] != config.SAN_MARTIN) & datos["proyeccion"].notna()]
    if not prestados:
        d = d[d["a_prestamo"] == 0]
    columna = {"Proyección": "puntaje", "Minutos jugados": "participacion", "Goles cada 90'": "goles_90"}[orden]
    top = d.sort_values(columna, ascending=False).head(10).reset_index(drop=True)
    if top.empty:
        st.info("No hay jugadores con esos filtros. Probá subir la edad máxima.")
        return

    st.subheader(f"{len(top)} candidatos de {len(d)} jugadores")
    st.caption(f"Son datos de la Primera Nacional {temporada}: muestran cómo trabaja el sistema, no quién está disponible hoy. "
               "Tocá la casilla de una fila para ver la ficha.")
    tabla = pd.DataFrame({"Jugador": top["nombre"], "Club": top["club"], "Edad": top["edad"].astype(int), "Proyección": top["proyeccion"].astype(int),
                          "Minutos jugados": (top["participacion"] * 100).round(), "Partidos": top["partidos"], "Goles": top["goles"]})
    eleccion = st.dataframe(tabla, hide_index=True, width="stretch", on_select="rerun", selection_mode="single-row",
                            key=f"tabla-{puesto}-{temporada}-{edad_maxima}-{orden}-{prestados}",
                            column_config={"Proyección": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%d", help="0 a 100, comparado con todos los jugadores de la temporada."),
                                           "Minutos jugados": st.column_config.NumberColumn(format="%d%%", help="Parte de los minutos de su equipo que jugó.")})
    filas = eleccion.selection.rows
    ficha(top.iloc[filas[0] if filas else 0])


def ficha(j):
    st.divider()
    izq, der = st.columns([3, 1], vertical_alignment="bottom")
    izq.subheader(j["nombre"])
    izq.caption(f"{j['posicion']} · {j['club']} · {int(j['edad'])} años al cierre de {j['temporada']} · {j['nacionalidad']}")
    clave = (int(j["jugador_id"]), int(j["temporada"]))
    if clave in st.session_state.lista:
        der.button("Ya está en la lista corta", disabled=True, width="stretch")
    elif der.button("Agregar a la lista corta", type="primary", width="stretch"):
        st.session_state.lista[clave] = 0
        st.rerun()

    c1, c2 = st.columns(2)
    c1.markdown("**A favor**\n\n" + "\n".join(f"- {m}" for m in informe.motivos(j)))
    c2.markdown("**Para revisar**\n\n" + "\n".join(f"- {a}" for a in informe.alertas(j, informe.clubes_recientes(j, pases))))

    st.markdown(f"**Contra los de San Martín en {j['temporada']}**")
    propios = datos[(datos["club_id"] == config.SAN_MARTIN) & (datos["temporada"] == j["temporada"]) & (datos["posicion"] == j["posicion"])]
    propios = propios.sort_values("minutos", ascending=False)
    if propios.empty:
        st.info("San Martín no tuvo jugadores de este puesto con 900 minutos o más en esa temporada.")
        return
    if propios.iloc[0]["cobertura"] < 0.95:
        st.warning(f"A la API le faltan datos de San Martín en {j['temporada']}: sus jugadores pueden tener más minutos y goles de los que se ven.")
    elegidos = st.multiselect("Compararlo con", propios["nombre"], default=list(propios["nombre"][:1]), max_selections=2, key=f"vs-{clave}")
    st.plotly_chart(grafico_comparar(pd.concat([j.to_frame().T, propios[propios["nombre"].isin(elegidos)]])), width="stretch", config={"displayModeBar": False})
    st.caption("Cada barra dice a qué porcentaje de los jugadores de su puesto supera. En disciplina, más alto es menos tarjetas.")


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
        c1.markdown(f"**{j['nombre']}**  \n{j['posicion']} · {j['club']} {clave[1]} · {int(j['edad'])} años · proyección {int(j['proyeccion'])}")
        sueldo = c2.number_input("Sueldo mensual estimado ($)", min_value=0, value=sueldo, step=100_000, key=f"sueldo-{clave}")
        if c3.button("Quitar", key=f"quitar-{clave}", width="stretch"):
            del st.session_state.lista[clave]
            st.rerun()
        st.session_state.lista[clave] = sueldo
        filas.append({"Jugador": j["nombre"], "Puesto": j["posicion"], "Club": j["club"], "Temporada": clave[1], "Edad": int(j["edad"]),
                      "Proyección": int(j["proyeccion"]), "Sueldo mensual estimado": sueldo})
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


def pagina_prueba():
    st.header("¿El sistema acierta?")
    st.write("Para cada temporada, el modelo aprende de la otra y elige 20 jugadores. Después se mira cuántos se fueron a un club de Primera "
             "o del exterior al año siguiente. Los jugadores a préstamo no cuentan, porque muchos solo vuelven a su club.")
    p = datos[datos["proyeccion"].notna()].copy()
    p["se_fue"] = p["destino"] != ""
    r = evaluar(p)
    etiquetas = [f"{t} → {t + 1}" for t in r["temporada"]]
    fig = go.Figure()
    for nombre, col, color in [("Los 20 elegidos", "tasa_elegidos", COLORES[0]), ("Promedio de todos", "tasa_base", GRIS)]:
        v = (r[col] * 100).round()
        fig.add_bar(name=nombre, y=etiquetas, x=v, orientation="h", marker=dict(color=color, cornerradius=4), text=[f"{x:.0f}%" for x in v],
                    textposition="outside", cliponaxis=False, hovertemplate="%{y}: %{x}%<extra>" + nombre + "</extra>")
    fig.update_xaxes(range=[0, 100], visible=False)
    fig.update_yaxes(autorange="reversed")
    st.markdown("**Porcentaje que se fue a Primera o al exterior**")
    st.plotly_chart(limpiar(fig, 230), width="stretch", config={"displayModeBar": False})

    t = st.selectbox("Ver los 20 elegidos de", sorted(p["temporada"].unique(), reverse=True))
    top = p[(p["temporada"] == t) & (p["a_prestamo"] == 0)].sort_values("puntaje", ascending=False).head(20)
    st.dataframe(pd.DataFrame({"Jugador": top["nombre"], "Puesto": top["posicion"], "Club": top["club"], "Edad": top["edad"].astype(int),
                               f"Qué pasó en {t + 1}": top["destino"].map({"Primera": "✅ Se fue a Primera", "exterior": "✅ Se fue al exterior", "": "Sin salto registrado"})}),
                 hide_index=True, width="stretch", height=738)
    st.subheader("Qué no dice")
    st.markdown("- Predice a quién van a **contratar**, no quién va a **rendir**.\n"
                "- La versión final se eligió entre tres mirando estos mismos resultados, así que el acierto puede ser algo optimista. Falta probarlo con 2025 y 2026.\n"
                "- La fuente no trae asistencias, pases ni quites en esta categoría.\n"
                "- «Exterior» incluye cualquier liga, también algunas de menor nivel.")


st.title("Radar del Ascenso")
st.caption("Jugadores de la Primera Nacional para mirar primero, pensado para San Martín de Tucumán.")
cantidad = len(st.session_state.lista)
nav = st.navigation([st.Page(pagina_buscar, title="Buscar", icon="🔎", default=True),
                     st.Page(pagina_lista, title=f"Lista corta ({cantidad})" if cantidad else "Lista corta", icon="📋", url_path="lista"),
                     st.Page(pagina_prueba, title="¿Acierta?", icon="🎯", url_path="acierta")])
nav.run()
