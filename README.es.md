# Radar del Ascenso

[English](README.md) · **Español**

Sistema de scouting de la Primera Nacional argentina, pensado para San Martín de Tucumán. Dice a quién conviene ir a ver primero, con motivos que se pueden comprobar, arma listas de candidatos por puesto y analiza cuánto jugaron los refuerzos.

![Pantalla de búsqueda](docs/buscar.png)

## Qué se puede hacer

- **Buscar** candidatos por puesto y edad, con una recomendación y sus motivos, una ficha de cuatro preguntas y una comparación con los de San Martín.
- **Armar una lista corta** con sueldos estimados y ver si entra en el presupuesto.
- **Ver cómo ficha San Martín** frente a los otros clubes: cuánto jugaron sus refuerzos, edades y de dónde trae a los jugadores.

## Qué encontramos

Refuerzos de los mercados de verano de 2022, 2023 y 2024 (1.883 en toda la categoría, 50 de San Martín):

- **Solo el 35% de los refuerzos** de los otros clubes juega la mitad de los minutos o más (de 1.613 con minutos). En San Martín, el 29% (13 de 45). Con tan pocos casos, la diferencia puede ser en parte casualidad.
- **Los de 29 años o más juegan más** que los menores de 26: 42% contra 27%.
- **San Martín trae del exterior el doble que el resto** (22% contra 10%, mercados de 2023 y 2024: no hay categorías de 2021 para ubicar a los de 2022).
- **Los que venían jugando mucho siguen jugando.** De los refuerzos que el año anterior jugaron el 65% de los minutos o más, el 62% (74 de 120) jugó la mitad o más en su club nuevo. Si venían de jugar menos del 35%, el 28% (64 de 227). Mercados de 2023 y 2024.
- **La recomendación del año anterior se nota en los minutos.** De los refuerzos que el año antes del pase decían «Ir a verlo primero», el 63% (52 de 83) jugó la mitad de los minutos o más en su club nuevo; de los que decían «Seguirlo», el 40% (100 de 253). En 2023, con reglas fijadas antes de sumar los datos de 2022: 61% (27 de 44) contra 42% (49 de 117). Mide si jugaron, no si jugaron bien.

## Análisis: tres preguntas sobre los refuerzos

[`notebooks/analisis.ipynb`](notebooks/analisis.ipynb) tiene los gráficos y las conclusiones:

1. **¿El que viene de jugar mucho se afianza?** Ayuda bastante (62% contra 28%), pero no es una garantía.
2. **¿Conviene mirar una temporada o dos?** En 2024, los que habían jugado mucho solo dos años antes se afianzaron en un 62% (15 de 24), contra el 26% (29 de 110) de los que no lo hicieron ningún año. Es un solo mercado: una señal para seguir probando.
3. **¿De qué categoría conviene traer?** Primera Nacional (39%), Primera (38%) y exterior (34%) dan parecido; el resto, 25%.

## La recomendación

No hay nota. Cada ficha es un informe corto que dice a quién ir a ver primero y por qué. Las reglas están en `radar/evaluacion.py`, en este orden:

1. **Faltan datos**: la API tiene un error marcado en el jugador o a su club le faltan más del 5% de los titulares.
2. **Ir a verlo primero**: jugó el 65% de los minutos o más, no está entre el 15% con más tarjetas de su puesto (no se aplica a arqueros) y, si es delantero, hace más goles cada 90' que la mitad de los delanteros.
3. **Seguirlo**: el resto. Los motivos dicen qué le faltó.

Cada recomendación trae sus motivos, con números que se pueden comprobar. La edad, el préstamo y los cambios de club son avisos: se muestran, pero no cambian la recomendación.

La ficha responde cuatro preguntas: ¿qué hizo?, ¿fue titular?, ¿qué pasó con casos parecidos? y ¿qué falta saber?

**Límites**
- Cuenta cómo le fue al jugador, no cómo le va a ir.
- La fuente no trae asistencias, pases ni quites en esta categoría: la calidad hay que verla en la cancha.
- «Casos parecidos» describe a un grupo de refuerzos, no es la probabilidad de un jugador, y mide si jugaron, no si jugaron bien.

Los motivos de cada decisión, y por qué se sacó la nota de 1 a 10, están en [docs/decisiones.md](docs/decisiones.md).

## Cómo está armado

```
API-Football → notebooks/ → radar/carga.py → base de datos → radar/comparacion.py → radar/fichajes.py → app.py
                                                 radar/evaluacion.py (reglas)
```

| Carpeta | Qué tiene |
|---|---|
| `notebooks/` | Descarga desde Google Colab |
| `sql/esquema.sql` | Tablas y vistas (acumulados por club y por jugador) |
| `radar/` | Limpieza y carga, comparación con los del puesto, reglas de la recomendación, fichajes y textos de la ficha |
| `datos/referencia/` | Categoría y país de los clubes, y errores de la API corregidos a mano |
| `datos/ejemplo/` | Datos inventados para probarlo sin clave (`python -m radar.ejemplo`) |
| `app.py`, `pantallas/` | Dashboard en Streamlit: Inicio, Buscar, Lista corta y Fichajes |
| `tests/` | Pruebas con datos inventados, corren solas en GitHub Actions |

Python · pandas · SQL (PostgreSQL o SQLite) · Streamlit · Plotly · pytest

## Probalo en 2 minutos

Sin clave de la API, con datos de ejemplo inventados (jugadores y clubes ficticios, salvo San Martín):

```
git clone https://github.com/wevillegas/radar-ascenso.git
cd radar-ascenso
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m radar --ejemplo
.venv\Scripts\python -m streamlit run app.py
```

En Mac o Linux: `python3 -m venv .venv` y `.venv/bin/python` en lugar de `.venv\Scripts\python`.

El tablero muestra arriba el aviso «Datos de ejemplo inventados». Los datos están en `datos/ejemplo/` y se generan con `python -m radar.ejemplo` (semilla fija: siempre salen iguales). Se cargan en `radar_ejemplo.db`, aparte de la base real.

## Cómo usarlo

1. Con Python 3.11 o más nuevo, creá un entorno e instalá las dependencias. En Windows:
   ```
   py -3.12 -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   ```
2. Poné estos tres archivos en `datos/entrada/`:
   - `jugadores_temporada.csv` y `partidos.csv`: salen de `notebooks/descargar_datos_scouting.ipynb`, con una clave gratuita de [API-Football](https://www.api-football.com).
   - `apifootball_transfers.csv`: sale del notebook de [taller-datos-futbol](https://github.com/wevillegas/taller-datos-futbol).
3. Cargá los datos y abrí el dashboard:
   ```
   .venv\Scripts\python -m radar
   .venv\Scripts\python -m streamlit run app.py
   ```

Sin configurar nada usa SQLite (`radar.db`; si no existe, la app abre `radar_ejemplo.db`). Para PostgreSQL, definí la variable `DATABASE_URL` (`postgresql+psycopg2://usuario:clave@host/base`).

Los datos de API-Football no están en el repositorio porque sus condiciones de uso no permiten redistribuirlos.

## Créditos

Proyecto de Wenceslao José Villegas. La tabla de países (`datos/referencia/paises_clubes.csv`) y la descarga de pases vienen del trabajo hecho con Julio Esteban Robinson y Rodrigo Toledo en el Taller de Ciencia de Datos (UNSTA, 2026).

[Portfolio](https://wevillegas.vercel.app/) · [GitHub](https://github.com/wevillegas)
