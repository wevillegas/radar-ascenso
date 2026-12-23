# Diseño

Software de scouting profesional, a la altura de Wyscout o StatsBomb IQ: fondo gris claro, paneles blancos con línea fina, filtros fijos al costado, la tabla de jugadores primero y gráficos chicos y precisos. Nada decorativo: el diseño ayuda a leer.

## Regla principal
**Un color, un significado.** Azul = el candidato. Rojo = San Martín (o la acción principal de la pantalla). Gris = el resto. Ningún dato depende solo del color: cada barra lleva su número, San Martín además tiene otra forma (cuadrados en los mapas, rayas más altas en la ubicación de la nota) y las notas sombreadas siempre tienen el número escrito.

## Colores
| Token | Hex | Uso |
|---|---|---|
| Tinta | `#161A21` | Texto |
| Grafito | `#59606C` | Texto secundario, rótulos y ejes |
| Fondo | `#F3F4F6` | Fondo de la app |
| Panel | `#FFFFFF` | Paneles, barra lateral, barra superior |
| Línea | `#DCDFE4` / `#E6E8EC` | Bordes y grilla |
| Azul | `#24456E` | Candidato, barras de minutos, enlaces |
| Azul claro | `#7F9BC0` | Segundo candidato al comparar |
| Rojo | `#C8102E` | San Martín, botón principal |
| Rojo medio | `#E58A97` | Segundo jugador de San Martín al comparar |
| Gris dato | `#9AA1AD` | Otros clubes (solo en gráficos) |
| Riel | `#EEF0F3` | Fondo de las barras hasta 100 |

Están en tres lugares que tienen que coincidir: `.streamlit/config.toml` (tema), `estilo.css` (`:root`) y `pantallas/comun.py` (gráficos).

## Tipografía
- **Barlow** para texto, tablas, gráficos y botones, con cifras tabulares.
- **Barlow Semi Condensed** para títulos.
- Títulos chicos y firmes: 1,75 / 1,25 / 1,06 rem. Base de 15 px.

## Componentes propios
- **Fila de datos** (`fila_datos()`, `.datos`): rótulo, valor y la base sobre la que se calculó, separados por líneas finas.
- **Paneles** (`st.container(border=True, key="panel-…")`): blancos sobre el fondo gris.
- **Recomendación en tablas** (`tabla()`): «Ir a verlo primero» en negrita con fondo azul claro, «Faltan datos» en gris e itálica; el texto siempre está, el color solo acompaña. En la ficha va con ícono (ojo, marcador, pregunta).
- **Mapa del puesto**: todos los del puesto por minutos contra lo que más importa en el puesto (goles cada 90', tarjetas cada 90' o goles recibidos por el equipo); los diez de la tabla en rombos azules, San Martín en cuadrados rojos.
- **Minutos del puesto**: una raya por jugador del puesto según sus minutos, con la línea del 65%; San Martín en rojo y más alto; el candidato es el rombo.
- **Reparto del presupuesto**: una barra con un tramo por jugador y una línea punteada en el presupuesto.

## Gráficos
Barras horizontales finas con el valor escrito, escala de 0 a 100 en todos y riel de fondo cuando hay una sola serie. Mapas de puntos con grilla fina y rótulos chicos en gris (`ejes()`). Cada leyenda dice sobre cuántos casos se calculó. Debajo de cada gráfico hay un texto oculto con los valores, para lectores de pantalla.

## Accesibilidad y celular
- Objetivos táctiles de 44 px como mínimo en botones, opciones y menú.
- Foco visible al navegar con el teclado.
- Renglones de 80 caracteres como máximo.
- En el celular los filtros quedan en el botón » de arriba (y la pantalla lo dice), las columnas se apilan y la fila de datos pasa a dos columnas.
- Sin animaciones.
