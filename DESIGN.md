# Diseño

Una planilla de scouting de cuerpo técnico: fondo claro, mucho orden y números grandes y angostos, como en un tablero de estadio. Es una herramienta de trabajo, así que el diseño no se luce: ayuda a leer.

## Regla principal
**Un color, un significado.** Rojo = San Martín (o la acción principal de la pantalla). Tinta = el candidato. Gris = el resto. Ningún dato depende solo del color: cada barra lleva su número, las rayas de San Martín son además más altas y el presupuesto excedido se ve rayado.

## Colores
| Token | Hex | Uso |
|---|---|---|
| Tinta | `#1C1B1A` | Texto, candidato en los gráficos |
| Grafito | `#57534E` | Texto secundario y textos chicos (7,6:1) |
| Superficie | `#F6F5F3` | Paneles y bloque de la nota |
| Línea | `#E3E0DB` | Bordes |
| Rojo | `#C8102E` | San Martín, botón principal (5,9:1) |
| Rojo medio | `#E07A8A` | Segundo jugador de San Martín al comparar |
| Gris dato | `#8F8A84` | Otros clubes (3,4:1, solo en gráficos) |
| Pizarra | `#4A6B85` | Segundo candidato al comparar, avisos informativos |

Están en tres lugares que tienen que coincidir: `.streamlit/config.toml` (tema), `estilo.css` (`:root`) y `pantallas/comun.py` (gráficos).

## Tipografía
- **Archivo** para texto, tablas y botones, con cifras tabulares.
- **Archivo Narrow** para títulos y números grandes: la nota, los hallazgos y las métricas.
- Títulos: 2,5 / 1,5 / 1,25 rem. Un título principal (h1) por pantalla, secciones en h2 y subsecciones en h3.

## Componentes propios
- **Bloque de la nota** (`.nota-bloque`, `.nota-chica`): número grande con su temporada y su escala.
- **Fila de hallazgo** (`.hallazgo`): cifra, frase y la base sobre la que se calculó.
- **Ubicación de la nota**: una raya por jugador del puesto; San Martín en rojo y más alto; el candidato es el rombo.
- **Barra de presupuesto** (`.presupuesto`): llena en tinta y rayada cuando te pasás.

## Gráficos
Barras horizontales con el valor escrito, sin ejes ni grilla, con una escala de 0 a 100 en todos. Cada leyenda dice sobre cuántos casos se calculó. Debajo de cada gráfico hay un texto oculto con los valores, para lectores de pantalla. Todo pasa por `barras()` en `pantallas/comun.py`.

## Accesibilidad y celular
- Objetivos táctiles de 44 px como mínimo en botones, opciones y menú.
- Foco visible en rojo al navegar con el teclado.
- Renglones de 72 caracteres como máximo.
- En el celular las columnas se apilan; en las tablas, lo más importante va primero.
- Sin animaciones.
