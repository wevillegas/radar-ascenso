"""Lista corta con sueldos y presupuesto. Todo vive en st.session_state: no se pierde al cambiar de pantalla."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from radar import config, informe
from pantallas.comun import AZUL, AZUL_CLARO, GRAFITO, ICONOS, LINEA, PAGINAS, TINTA, cargar, fila_datos, limpiar


def pesos(millones):
    """Las casillas trabajan en millones (12,5) para que no haya que tipear seis ceros; guardamos pesos."""
    return int(round(millones * 1_000_000))


def clave_sueldo(clave):
    return f"sueldo-{clave[0]}-{clave[1]}"


def pagina():
    datos, _, _ = cargar()
    lista = st.session_state.lista
    st.title("Lista corta")
    if not lista:
        st.info("Todavía no agregaste a nadie. Buscá un puesto, elegí un jugador y tocá «Agregar a la lista corta».", icon=":material/playlist_add:")
        if st.button("Buscar jugadores", type="primary", icon=":material/search:"):
            st.switch_page(PAGINAS["buscar"])
        return

    # Los sueldos que se acaban de tocar ya están en el estado de sus casillas: así el resumen de arriba está al día
    for clave in lista:
        if clave_sueldo(clave) in st.session_state:
            lista[clave] = pesos(st.session_state[clave_sueldo(clave)])
    jugadores = {clave: datos[(datos["jugador_id"] == clave[0]) & (datos["temporada"] == clave[1])].iloc[0] for clave in lista}
    resumen(lista, jugadores)

    st.header(f"{len(lista)} {'jugador' if len(lista) == 1 else 'jugadores'}")
    st.caption(f"Los sueldos no son públicos: cargá tu estimación. El básico de AFA para la categoría en 2026 es {informe.pesos(config.SUELDO_MINIMO)}.")
    filas = []
    for clave, j in jugadores.items():
        with st.container(border=True, key=f"panel-jugador-{clave[0]}-{clave[1]}"):
            c1, c2 = st.columns([3, 2], gap="medium", vertical_alignment="center")
            with c1:
                st.markdown(f"**{j['nombre']}**  \n{j['posicion']} en {j['club']}, {clave[1]}. {int(j['edad'])} años.  \n"
                            f"{ICONOS[j['recomendacion']]} {j['recomendacion']}")
                fila_datos([("Minutos", f"{j['participacion'] * 100:.0f}%", ""), ("Goles", f"{j['goles']:.0f}", ""),
                            ("Tarjetas", f"{j['amarillas'] + j['rojas']:.0f}", ""), ("Partidos", f"{j['partidos']:.0f}", "")])
            with c2:
                sueldo = pesos(st.number_input("Sueldo mensual estimado (millones de $)", min_value=0.0, value=lista[clave] / 1_000_000, step=0.5,
                                               format="%.2f", key=clave_sueldo(clave)))
                if st.button("Quitar de la lista", icon=":material/close:", key=f"quitar-{clave}"):
                    del lista[clave]
                    st.rerun()
                lista[clave] = sueldo
                por_partido = sueldo * 12 / j["partidos"]
                if sueldo:
                    st.caption(f"{informe.pesos(sueldo)} por mes. Si repite los {j['partidos']} partidos de {clave[1]}, cada uno costaría {informe.pesos(por_partido)}.")
        filas.append({"Jugador": j["nombre"], "Puesto": j["posicion"], "Club": j["club"], "Temporada": clave[1], "Edad": int(j["edad"]), "Recomendación": j["recomendacion"],
                      "Sueldo mensual estimado": sueldo, "Costo por partido": round(por_partido)})

    st.download_button("Descargar la lista (CSV)", pd.DataFrame(filas).to_csv(index=False).encode("utf-8-sig"), "lista_corta.csv", "text/csv",
                       icon=":material/download:")
    st.caption("La lista se guarda mientras tengas abierta esta pestaña. Para conservarla, descargala.")


def resumen(lista, jugadores):
    sueldos = list(lista.values())
    total, sin_sueldo = sum(sueldos), sueldos.count(0)
    with st.container(border=True, key="panel-presupuesto"):
        izq, der = st.columns([2, 3], gap="medium")
        presupuesto = pesos(izq.number_input("Presupuesto mensual para refuerzos (millones de $)", min_value=0.0,
                                             value=st.session_state.get("presupuesto", 20_000_000) / 1_000_000, step=1.0, format="%.1f",
                                             help="El valor inicial es un ejemplo. Poné el que corresponda."))
        st.session_state.presupuesto = presupuesto
        izq.caption(f"{informe.pesos(presupuesto)} por mes.")
        m1, m2 = der.columns(2)
        m1.metric("Total mensual", informe.pesos(total))
        m2.metric("Te sobra" if total <= presupuesto else "Te pasás por", informe.pesos(abs(presupuesto - total)))

        usado = total / presupuesto if presupuesto else 0
        texto = (f"Usás el {usado * 100:.0f}% del presupuesto" if total <= presupuesto
                 else f"Te pasás un {(usado - 1) * 100:.0f}% del presupuesto")
        reparto(lista, jugadores, presupuesto)
        st.html(f'<p class="presupuesto-texto">{texto}. Cada tramo de la barra es un jugador; la línea punteada es el presupuesto.</p>')
    if sin_sueldo:
        st.warning(f"Falta cargar el sueldo de {sin_sueldo} {'jugador' if sin_sueldo == 1 else 'jugadores'}: el total está incompleto.", icon=":material/warning:")


def reparto(lista, jugadores, presupuesto):
    """Una barra con un tramo por jugador y una raya en el presupuesto: se ve quién se come la plata."""
    fig = go.Figure()
    for clave, sueldo in lista.items():
        if sueldo:
            j = jugadores[clave]
            apellido = j["nombre"].split()[-1]
            fig.add_bar(y=[""], x=[sueldo / 1e6], orientation="h", name=apellido, marker=dict(color=[AZUL, AZUL_CLARO][len(fig.data) % 2],
                                                                                              line=dict(color="#FFFFFF", width=2)),
                        text=f"{apellido} {informe.coma(sueldo / 1e6)} M", textposition="inside", insidetextanchor="middle",
                        textfont=dict(color="#FFFFFF", size=12), hovertemplate=f"{j['nombre']}: {informe.pesos(sueldo)}<extra></extra>")
    techo = max(presupuesto, sum(lista.values())) / 1e6 * 1.08 or 1
    fig.add_vline(x=presupuesto / 1e6, line=dict(color=TINTA, width=2, dash="dash"))
    fig.add_annotation(x=presupuesto / 1e6, y=1, yref="paper", yanchor="bottom", text="Presupuesto", showarrow=False, font=dict(color=TINTA, size=12))
    fig.update_xaxes(range=[0, techo], ticksuffix=" M", showgrid=True, gridcolor=LINEA, tickfont=dict(color=GRAFITO, size=12), fixedrange=True)
    fig.update_yaxes(visible=False, fixedrange=True)
    limpiar(fig, 120).update_layout(barmode="stack", showlegend=False, margin=dict(l=0, r=8, t=24, b=24), bargap=0.25)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
