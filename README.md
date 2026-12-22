# Radar del Ascenso

Sistema de scouting de la Primera Nacional argentina, pensado para San Martín de Tucumán. Pone una nota a cada jugador según su desempeño, arma listas de candidatos por puesto y analiza qué refuerzos funcionaron.

![Pantalla de búsqueda](docs/buscar.png)

## Qué se puede hacer

- **Buscar** candidatos por puesto, edad y nota, con lo que tienen a favor, lo que hay que revisar y una comparación con los de San Martín.
- **Armar una lista corta** con sueldos estimados y ver si entra en el presupuesto.
- **Ver cómo ficha San Martín** frente a los otros clubes: aciertos, edades y de dónde trae a los jugadores.

## Qué encontramos

Refuerzos de los mercados de verano de 2023 y 2024 (1.313 en toda la categoría, 37 de San Martín):

- **Solo el 35% de los refuerzos** de los otros clubes juega la mitad de los minutos o más. En San Martín, el 24% (8 de 33 con datos). Con tan pocos casos, la diferencia puede ser en parte casualidad.
- **Los de 29 años o más juegan más** que los menores de 26: 43% contra 26%.
- **San Martín trae del exterior el doble que el resto** (22% contra 10%). Esos refuerzos rinden parecido a los demás.
- **La nota de un año casi no anticipa la del siguiente** (correlación de 0,05 en 284 jugadores). Fichar por una sola buena temporada es arriesgado.

## La nota

Va de 1 a 10 y compara al jugador con los de su puesto y su temporada:

| | Delantero | Mediocampista | Defensor | Arquero |
|---|---|---|---|---|
| Goles cada 90' | 50% | 20% | 5% | – |
| Continuidad (minutos y titularidades) | 35% | 60% | 60% | 40% |
| Equipo | 10% | 15% | 30% | 60% |
| Disciplina | 5% | 5% | 5% | – |

**Límites**
- Cuenta cómo le fue al jugador, no cómo le va a ir.
- La fuente no trae asistencias, pases ni quites en esta categoría. En volantes y defensores la nota depende mucho de los minutos.
- Se parece poco a los puntajes que publicó La Gaceta para San Martín (correlación de 0,3 en 26 casos, con 15 partidos).

Los motivos de cada decisión están en [docs/decisiones.md](docs/decisiones.md).

## Cómo está armado

```
API-Football → notebooks/ → radar/carga.py → base de datos → radar/nota.py → radar/fichajes.py → app.py
```

| Carpeta | Qué tiene |
|---|---|
| `notebooks/` | Descarga desde Google Colab |
| `sql/esquema.sql` | Tablas y vistas (acumulados por club y por jugador) |
| `radar/` | Limpieza y carga, nota, fichajes y textos de la ficha |
| `datos/referencia/` | Categoría y país de los clubes, y errores de la API corregidos a mano |
| `app.py` | Dashboard en Streamlit |
| `tests/` | Pruebas con datos inventados, corren solas en GitHub Actions |

Python · pandas · SQL (PostgreSQL o SQLite) · Streamlit · Plotly · pytest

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

Sin configurar nada usa SQLite. Para PostgreSQL, definí la variable `DATABASE_URL` (`postgresql+psycopg2://usuario:clave@host/base`).

Los datos de API-Football no están en el repositorio porque sus condiciones de uso no permiten redistribuirlos.

## Créditos

Proyecto de Wenceslao José Villegas. La tabla de países (`datos/referencia/paises_clubes.csv`) y la descarga de pases vienen del trabajo hecho con Julio Esteban Robinson y Rodrigo Toledo en el Taller de Ciencia de Datos (UNSTA, 2026).
