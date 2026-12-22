"""Portada: qué es, los datos de la base, tres hallazgos con su gráfico y por dónde empezar. Todos los números salen de la base."""
import plotly.graph_objects as go
import streamlit as st

from radar import config, hallazgos, informe
from pantallas.comun import (AZUL, GRAFITO, GRIS, PAGINAS, ROJO, barras, cargar, ejes, enumerar, fila_datos, limpiar, miles,
                             porcentaje)


def pagina():
    datos, _, fichajes = cargar()
    h = hallazgos.calcular(datos, fichajes, config.SAN_MARTIN)

    izq, der = st.columns([3, 1], vertical_alignment="bottom")
    with izq:
        st.title("Radar del Ascenso")
        st.html('<p class="bajada">Scouting de la Primera Nacional para San Martín de Tucumán: una nota de 1 a 10 para cada jugador, '
                'candidatos por puesto y qué refuerzos funcionaron.</p>')
    if der.button("Buscar jugadores", type="primary", icon=":material/search:", width="stretch"):
        st.switch_page(PAGINAS["buscar"])
    st.write("")
    fila_datos([("Jugadores evaluados", miles(h["jugadores"]), f"Temporadas {enumerar(h['temporadas'])}"),
                ("Refuerzos analizados", miles(h["refuerzos"]), f"{h['refuerzos_sm']} de San Martín"),
                ("Minutos para tener nota", miles(config.MINUTOS_MINIMOS), "Por temporada"),
                ("Edad mínima", config.EDAD_MINIMA, "Al cierre de la temporada")])

    st.header("Qué encontramos")
    c1, c2, c3 = st.columns(3)
    with c1.container(border=True, key="panel-inicio-1", height="stretch"):
        st.html(f'<p class="hallazgo-cifra san-martin">{porcentaje(h["titulares_sm"])}</p>'
                f'<p class="hallazgo-texto">de los refuerzos de San Martín jugó la mitad de los minutos o más. En los otros clubes, el {porcentaje(h["titulares_resto"])}.</p>')
        barras(["San Martín", "Otros clubes"], [("Jugaron la mitad o más", [h["titulares_sm"] * 100, h["titulares_resto"] * 100], [ROJO, GRIS])],
               leyenda=False)
        st.html(f'<p class="hallazgo-base">{h["titulares_sm_n"]} de {h["con_datos_sm"]} refuerzos con datos. Son pocos casos: '
                'la diferencia puede ser en parte casualidad.</p>')
    with c2.container(border=True, key="panel-inicio-2", height="stretch"):
        st.html(f'<p class="hallazgo-cifra">{porcentaje(h["titulares_mayores"])}</p>'
                f'<p class="hallazgo-texto">de los refuerzos de {hallazgos.TRAMOS[2]} años o más jugó la mitad de los minutos. '
                f'Entre los menores de {hallazgos.TRAMOS[1]}, el {porcentaje(h["titulares_jovenes"])}.</p>')
        por_edad = hallazgos.titulares_por_edad(fichajes[fichajes["participacion"].notna() & (fichajes["club_id"] != config.SAN_MARTIN)]) * 100
        barras(list(por_edad.index), [("Jugaron la mitad o más", list(por_edad), [GRIS] * (len(por_edad) - 1) + [AZUL])], leyenda=False)
        st.html(f'<p class="hallazgo-base">Refuerzos de los otros clubes, {miles(h["con_datos_resto"])} con datos.</p>')
    with c3.container(border=True, key="panel-inicio-3", height="stretch"):
        st.html(f'<p class="hallazgo-cifra">{informe.coma(h["correlacion"], 2)}</p>'
                '<p class="hallazgo-texto">de relación entre la nota de un año y la del siguiente: casi ninguna. '
                'Fichar por una sola buena temporada es arriesgado.</p>')
        nube(hallazgos.temporadas_seguidas(datos))
        st.html(f'<p class="hallazgo-base">{h["correlacion_n"]} jugadores con {config.MINUTOS_MINIMOS} minutos o más en dos años seguidos. '
                'Si la nota se repitiera, los puntos caerían sobre la diagonal.</p>')

    izq, der = st.columns([3, 2])
    with izq.container(border=True, key="panel-inicio-4", height="stretch"):
        st.subheader("Antes de usarlo")
        faltan = h["peor_cobertura_sm"]
        dato_api = f"De San Martín {faltan[1]} tiene cargados el {porcentaje(faltan[0])} de los titulares." if faltan else ""
        st.markdown(f"""
- **La nota cuenta el pasado.** Dice cómo le fue a cada jugador, no cómo le va a ir.
- **Calidad sin verificar.** La fuente no trae pases ni quites: hay que verlo jugar.
- **A la API le faltan datos.** {dato_api}
- **Son pocos casos.** Las comparaciones de San Martín se apoyan en {h['con_datos_sm']} refuerzos.
""")
    with der.container(border=True, key="panel-inicio-5", height="stretch"):
        st.subheader("Cómo está hecho")
        st.html('<ol class="recorrido"><li><span>CSV de API-Football</span></li><li><span>pandas</span></li>'
                '<li><span>Base SQL</span></li><li><span>Nota de 1 a 10</span></li><li><span>Este tablero</span></li></ol>')
        st.markdown("Python, pandas, SQL (SQLite o PostgreSQL), Streamlit y Plotly. Pruebas automáticas en GitHub Actions. "
                    "Los motivos de cada decisión están en docs/decisiones.md.")
        st.page_link(PAGINAS["fichajes"], label="Ver cómo ficha San Martín", icon=":material/arrow_forward:")


def nube(seguidos):
    """Nota de un año contra la del siguiente, con la diagonal donde caerían si se repitiera."""
    fig = go.Figure()
    fig.add_scatter(x=[1, 10], y=[1, 10], mode="lines", line=dict(color=GRAFITO, dash="dot", width=1), hoverinfo="skip")
    fig.add_scatter(x=seguidos["nota_antes"], y=seguidos["nota"], mode="markers", text=seguidos["nombre"],
                    marker=dict(size=5, color=AZUL, opacity=.55, line=dict(width=0)),
                    hovertemplate="%{text}<br>Antes %{x:.1f}, después %{y:.1f}<extra></extra>")
    ejes(fig, "Nota de un año", "Nota del siguiente")
    fig.update_xaxes(range=[1, 10], dtick=3)
    fig.update_yaxes(range=[1, 10], dtick=3)
    limpiar(fig, 190).update_layout(showlegend=False, margin=dict(l=0, r=8, t=4, b=0))
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    st.html(f'<p class="solo-lector">Gráfico de puntos: {len(seguidos)} jugadores, nota de un año contra la del siguiente, sin relación visible.</p>')
