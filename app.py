"""Radar del Ascenso: a quién fichar, para San Martín de Tucumán.

Uso:  streamlit run app.py
"""
import streamlit as st

from pantallas import buscar, comun, fichajes, inicio, lista
from radar import config

st.set_page_config(page_title="Radar del Ascenso", page_icon=":material/radar:", layout="wide")
st.html(comun.ESTILO)

# Sin DATABASE_URL ni radar.db, usa los datos inventados: el aviso queda arriba en todas las pantallas
if config.usar_ejemplo():
    config.DATABASE_URL = config.EJEMPLO_URL
    st.warning("**Datos de ejemplo inventados.** Jugadores, clubes y números no son reales: sirven para probar el tablero. "
               "Para usar los datos de la API, mirá «Cómo usarlo» en el README.", icon=":material/science:")

try:
    comun.cargar()
except Exception as error:
    st.error("No pude leer la base de datos. Ejecutá primero `python -m radar` (o `python -m radar --ejemplo` para probarlo con datos inventados).")
    st.caption(str(error)[:300])
    st.stop()

# Vive en la sesión: no se pierde al cambiar de pantalla
if "lista" not in st.session_state:
    st.session_state.lista = {}      # clave: (jugador_id, temporada)  valor: sueldo estimado

cantidad = len(st.session_state.lista)
comun.PAGINAS.update(
    inicio=st.Page(inicio.pagina, title="Inicio", icon=":material/home:", default=True),
    buscar=st.Page(buscar.pagina, title="Buscar", icon=":material/search:", url_path="buscar"),
    lista=st.Page(lista.pagina, title=f"Lista corta ({cantidad})" if cantidad else "Lista corta", icon=":material/list_alt:", url_path="lista"),
    fichajes=st.Page(fichajes.pagina, title="Fichajes de San Martín", icon=":material/bar_chart:", url_path="fichajes"),
)
st.navigation(list(comun.PAGINAS.values()), position="top").run()
