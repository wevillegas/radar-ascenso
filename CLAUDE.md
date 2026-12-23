# Radar del Ascenso

Scouting de la Primera Nacional argentina para que San Martín de Tucumán decida a quién fichar. Proyecto de CV: lo miran un reclutador (un minuto) y un director deportivo (quiere encontrar jugadores rápido).

Recorrido: CSV en `datos/entrada` → `python -m radar` → `radar.db` → `app.py` (Streamlit + Plotly).
Datos de ejemplo inventados: `python -m radar --ejemplo` → `radar_ejemplo.db` (la app lo usa si no hay `radar.db` ni DATABASE_URL).
Pantallas en `pantallas/`: Inicio, Buscar (con la ficha), Lista corta, Fichajes. `app.py` solo arma la navegación.

## Entorno (Windows)
- Siempre `.venv\Scripts\python`, nunca `python` solo (apunta a MSYS2).
- Dashboard: `.venv\Scripts\python -m streamlit run app.py`
- Pruebas: `.venv\Scripts\python -m pytest -q` (tienen que pasar todas)

## Límites
- Streamlit: primero lo nativo (tema en `.streamlit/config.toml`, columnas, contenedores). CSS propio solo en `estilo.css`.
- No tocar los cálculos: `radar/carga.py`, `radar/comparacion.py`, `radar/evaluacion.py`, `radar/fichajes.py`, `sql/`. Si hay un error, avisar.
- Ningún número escrito a mano: todo sale de la base.
- No borrar ni esconder advertencias (la recomendación no predice, casos parecidos no es una probabilidad, calidad sin verificar, faltan datos de la API, pocos casos).
- No inventar datos, fotos ni testimonios. Sin escudos ni logos.
- No depender solo del color; cuidar el contraste. Rojo = San Martín (o acción principal).
- La lista corta y los sueldos no se pierden al cambiar de pantalla.
- Textos en español rioplatense, claros y cortos.
- No subir CSV, `radar.db` ni claves. No hacer push ni merge a main sin preguntar.
