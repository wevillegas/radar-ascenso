"""Portada: qué es, qué encontramos y por dónde empezar. Todos los números salen de la base."""
import streamlit as st

from radar import config, hallazgos, informe
from pantallas.comun import PAGINAS, cargar, miles, porcentaje


def enumerar(valores):
    valores = [str(v) for v in valores]
    return valores[0] if len(valores) == 1 else ", ".join(valores[:-1]) + " y " + valores[-1]


def hallazgo(cifra, dato, base, san_martin=False):
    clase = "cifra san-martin" if san_martin else "cifra"
    return f'<div class="hallazgo"><div class="{clase}">{cifra}</div><div><p class="dato">{dato}</p><p class="base">{base}</p></div></div>'


def pagina():
    datos, _, fichajes = cargar()
    h = hallazgos.calcular(datos, fichajes, config.SAN_MARTIN)
    temporadas = enumerar(h["temporadas"])

    st.title("Radar del Ascenso")
    st.html(f'<p class="bajada">A quién fichar en la Primera Nacional, con datos. Pensado para San Martín de Tucumán.</p>'
            f'<p class="alcance">{miles(h["jugadores"])} jugadores evaluados en {temporadas} y {miles(h["refuerzos"])} refuerzos analizados.</p>')

    c1, c2, _ = st.columns([1, 1, 2])
    if c1.button("Buscar jugadores", type="primary", icon=":material/search:", width="stretch"):
        st.switch_page(PAGINAS["buscar"])
    if c2.button("Ver cómo ficha San Martín", width="stretch"):
        st.switch_page(PAGINAS["fichajes"])

    st.subheader("Qué encontramos")
    st.html(
        hallazgo(porcentaje(h["titulares_sm"]),
                 f"de los refuerzos de San Martín jugó la mitad de los minutos o más. En los otros clubes, el {porcentaje(h['titulares_resto'])}.",
                 f"{h['titulares_sm_n']} de {h['con_datos_sm']} refuerzos con datos. Son pocos casos: la diferencia puede ser en parte casualidad.",
                 san_martin=True)
        + hallazgo(porcentaje(h["titulares_mayores"]),
                   f"de los refuerzos de 29 años o más jugó la mitad de los minutos. Entre los menores de 26, el {porcentaje(h['titulares_jovenes'])}.",
                   f"Refuerzos de los otros clubes, {miles(h['con_datos_resto'])} con datos.")
        + hallazgo(informe.coma(h["correlacion"], 2),
                   "es la relación entre la nota de un año y la del siguiente: casi ninguna. Fichar por una sola buena temporada es arriesgado.",
                   f"Correlación en {h['correlacion_n']} jugadores con 900 minutos o más en dos años seguidos. 1 sería una relación perfecta; 0, ninguna.")
    )

    izq, der = st.columns(2, gap="large")
    with izq:
        st.subheader("Antes de usarlo")
        faltan = h["peor_cobertura_sm"]
        dato_api = (f"De San Martín {faltan[1]} tiene cargados el {porcentaje(faltan[0])} de los titulares." if faltan else "")
        st.markdown(f"""
- **La nota cuenta el pasado.** Dice cómo le fue a cada jugador, no cómo le va a ir.
- **Calidad sin verificar.** La fuente no trae pases ni quites: hay que verlo jugar.
- **A la API le faltan datos.** {dato_api}
- **Son pocos casos.** Las comparaciones de San Martín se apoyan en {h['con_datos_sm']} refuerzos.
""")
    with der:
        st.subheader("Cómo está hecho")
        st.html('<ol class="recorrido"><li><span>CSV de API-Football</span></li><li><span>Limpieza en pandas</span></li>'
                '<li><span>Base SQL</span></li><li><span>Nota de 1 a 10</span></li><li><span>Este tablero</span></li></ol>')
        st.markdown("Python, pandas, SQL (SQLite o PostgreSQL), Streamlit y Plotly. "
                    "Las pruebas corren solas en GitHub Actions. Los motivos de cada decisión están en docs/decisiones.md, en el repositorio.")
