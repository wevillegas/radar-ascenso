---
version: 1
slug: "app-py"
primary_target: "app.py"
related_targets: ["pantallas/inicio.py","pantallas/buscar.py","pantallas/lista.py","pantallas/fichajes.py"]
---

# Superficie: tablero Radar del Ascenso (todas las pantallas)

Modo: Operate (Inicio con un poco de Persuade). Audiencia: director deportivo (encontrar y comparar jugadores rápido, también en el celular) y reclutador (entender en 10 segundos).
Restricciones: Streamlit nativo primero, CSS en un solo archivo, números desde la base, advertencias visibles, rojo = San Martín o acción principal, sin escudos ni fotos.

## Direction contract
THESIS: El estándar del rubro hecho en serio: software de scouting profesional, a la altura de Wyscout o StatsBomb IQ. Rechaza el tablero decorativo (tarjetas, cifras gigantes, fondos oscuros con neón).
OWN-WORLD: Fondo gris claro frío #F3F4F6, paneles blancos con línea #DCDFE4, tinta #161A21, texto secundario #59606C. Azul pizarra #24456E para el candidato y lo interactivo secundario; rojo #C8102E solo para San Martín y la acción principal. Source Sans 3 en todo, cifras tabulares, radio 4px, sin sombras.
STORY: Elige puesto en la barra lateral, ve la tabla ordenada y el mapa del puesto, toca un jugador y lee su perfil de percentiles; lo suma a la lista corta y la arma con sueldos.
FIRST VIEWPORT: Portada: barra superior, nombre y una línea de qué es, fila compacta de datos de la base, botón rojo Buscar jugadores; debajo, tres hallazgos en paneles con gráfico chico y su base.
FORM: Canon del rubro (salida estándar elegida por el usuario), referencias Wyscout y StatsBomb IQ. Seed key 3e6b97ee.
FINISH: unreviewed and unverified until the finish reviewer returns.
