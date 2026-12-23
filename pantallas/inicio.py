"""Portada: qué es, los datos de la base, tres hallazgos con su gráfico y por dónde empezar. Todos los números salen de la base."""
import streamlit as st

from radar import config, evaluacion, hallazgos
from pantallas.comun import AZUL, GRIS, PAGINAS, ROJO, barras, cargar, enumerar, fila_datos, miles, porcentaje


def pagina():
    datos, _, fichajes = cargar()
    h = hallazgos.calcular(datos, fichajes, config.SAN_MARTIN)

    izq, der = st.columns([3, 1], vertical_alignment="bottom")
    with izq:
        st.title("Radar del Ascenso")
        st.html('<p class="bajada">Scouting de la Primera Nacional para San Martín de Tucumán: a quién conviene ir a ver primero, '
                'con motivos que se pueden comprobar, y cómo les fue a los refuerzos.</p>')
    if der.button("Buscar jugadores", type="primary", icon=":material/search:", width="stretch"):
        st.switch_page(PAGINAS["buscar"])
    st.write("")
    fila_datos([("Jugadores evaluados", miles(h["jugadores"]), f"Temporadas {enumerar(h['temporadas'])}"),
                ("Refuerzos analizados", miles(h["refuerzos"]), f"{h['refuerzos_sm']} de San Martín"),
                ("Minutos mínimos", miles(config.MINUTOS_MINIMOS), "Por temporada, para aparecer"),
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
        casos = h["casos"]
        alto, bajo = casos.iloc[-1], casos.iloc[0]
        st.html(f'<p class="hallazgo-cifra">{porcentaje(alto["parte"])}</p>'
                f'<p class="hallazgo-texto">de los refuerzos que venían de jugar el {casos.index[-1]} de los minutos volvió a jugar la mitad o más '
                f'en su club nuevo. Los que venían de jugar {casos.index[0].lower()}, el {porcentaje(bajo["parte"])}.</p>')
        barras([f"{t} ({n:.0f})" for t, n in zip(casos.index, casos["casos"])],
               [("Jugaron la mitad o más", list(casos["parte"] * 100), [GRIS] * (len(casos) - 1) + [AZUL])], leyenda=False)
        st.html(f'<p class="hallazgo-base">Refuerzos de los mercados de {enumerar(evaluacion.mercados_casos(fichajes))} que el año anterior '
                f'jugaron en la categoría, por sus minutos de ese año; entre paréntesis, '
                f'los casos. Habla de grupos, no de un jugador, y mide si jugaron, no si jugaron bien.</p>')

    with st.container(border=True, key="panel-inicio-validacion"):
        total, _ = hallazgos.validar(datos, fichajes)
        total = total[total["casos"] > 0]     # un grupo sin casos no se dibuja
        ir, seguir = total.loc[evaluacion.IR_A_VERLO], total.loc[evaluacion.SEGUIRLO]
        st.subheader("¿Sirve la recomendación?")
        izq, der = st.columns([2, 3], gap="medium", vertical_alignment="center")
        izq.html(f'<p class="hallazgo-cifra">{porcentaje(ir["parte"])}</p>'
                 f'<p class="hallazgo-texto">de los refuerzos que el año anterior al pase decían «{evaluacion.IR_A_VERLO}» jugó la mitad '
                 f'de los minutos o más en su club nuevo. De los que decían «{evaluacion.SEGUIRLO}», el {porcentaje(seguir["parte"])}.</p>')
        with der:
            barras([f"{r} ({n:.0f})" for r, n in zip(total.index, total["casos"])],
                   [("Jugaron la mitad o más", list(total["parte"] * 100), [AZUL if r == evaluacion.IR_A_VERLO else GRIS for r in total.index])],
                   leyenda=False)
        st.html('<p class="hallazgo-base">Refuerzos con minutos que el año anterior aparecían en el buscador; entre paréntesis, los casos. '
                'Mide si jugaron, no si jugaron bien.</p>')

    izq, der = st.columns([3, 2])
    with izq.container(border=True, key="panel-inicio-4", height="stretch"):
        st.subheader("Antes de usarlo")
        faltan = h["peor_cobertura_sm"]
        dato_api = f"De San Martín en {faltan[1]} está cargado el {porcentaje(faltan[0])} de los titulares." if faltan else ""
        st.markdown(f"""
- **Los datos cuentan el pasado.** Dicen cómo le fue a cada jugador, no cómo le va a ir.
- **Calidad sin verificar.** La fuente no trae pases ni quites: hay que verlo jugar.
- **A la API le faltan datos.** {dato_api}
- **Son pocos casos.** Las comparaciones de San Martín se apoyan en {h['con_datos_sm']} refuerzos.
""")
    with der.container(border=True, key="panel-inicio-5", height="stretch"):
        st.subheader("Cómo está hecho")
        st.html('<ol class="recorrido"><li><span>CSV de API-Football</span></li><li><span>pandas</span></li>'
                '<li><span>Base SQL</span></li><li><span>Reglas con motivos</span></li><li><span>Este tablero</span></li></ol>')
        st.markdown("Python, pandas, SQL (SQLite o PostgreSQL), Streamlit y Plotly. Pruebas automáticas en GitHub Actions. "
                    "Los motivos de cada decisión están en docs/decisiones.md.")
        st.page_link(PAGINAS["fichajes"], label="Ver cómo ficha San Martín", icon=":material/arrow_forward:")

