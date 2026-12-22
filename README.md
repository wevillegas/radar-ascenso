# Radar del Ascenso

Buscador de futbolistas de la Primera Nacional argentina para decidir **a quién mirar primero**, pensado para San Martín de Tucumán, un club que no puede competir en sueldos con Primera.

El sistema estima qué jugadores se van a ir a Primera o al exterior al año siguiente. La idea es llegar antes que los demás.

![Pantalla de búsqueda](docs/buscar.png)

## Resultado

| Temporada | Jugadores | Aciertos entre los 20 elegidos | Promedio de todos |
|---|---|---|---|
| 2023 → 2024 | 488 | 13 de 20 (65%) | 23% |
| 2024 → 2025 | 531 | 13 de 20 (65%) | 17% |

Cada temporada se puntúa con un modelo entrenado en la otra. Usa tres variables: edad, distancia a los 24 años y minutos jugados en comparación con su puesto. Sumar goles y goles recibidos por el equipo no mejoró la lista.

**Límites**
- Predice a quién van a contratar, no quién va a rendir.
- La versión final se eligió entre tres mirando estos resultados, así que el acierto puede ser algo optimista. Falta probarla con 2025 y 2026.
- En esta categoría la fuente no trae asistencias, pases ni quites.

Las decisiones y sus motivos están en [docs/decisiones.md](docs/decisiones.md).

## Cómo está armado

```
API-Football → notebooks/ (descarga) → radar/carga.py → base de datos → radar/modelo.py → app.py
```

| Carpeta | Qué tiene |
|---|---|
| `notebooks/` | Descarga desde Google Colab |
| `sql/esquema.sql` | Tablas y vistas (acumulados por club y por jugador) |
| `radar/` | Limpieza y carga, modelo, textos de la ficha |
| `app.py` | Dashboard en Streamlit |
| `tests/` | Pruebas con datos inventados, corren solas en GitHub Actions |

Python · pandas · SQL (PostgreSQL o SQLite) · scikit-learn · Streamlit · Plotly · pytest

## Cómo usarlo

1. Instalá las dependencias (Python 3.11 o más nuevo):
   ```
   pip install -r requirements.txt
   ```
2. Poné estos tres archivos en `datos/entrada/`. Los dos primeros salen de los notebooks de `notebooks/`, con una clave gratuita de [API-Football](https://www.api-football.com). El tercero, del notebook de [taller-datos-futbol](https://github.com/wevillegas/taller-datos-futbol):
   - `jugadores_temporada.csv`
   - `partidos.csv`
   - `apifootball_transfers.csv`
3. Cargá los datos y calculá la proyección:
   ```
   python -m radar.carga
   python -m radar.modelo
   ```
4. Abrí el dashboard:
   ```
   streamlit run app.py
   ```

Sin configurar nada usa SQLite. Para PostgreSQL, definí la variable `DATABASE_URL` (`postgresql+psycopg2://usuario:clave@host/base`).

Los datos de API-Football no están en el repositorio porque sus condiciones de uso no permiten redistribuirlos.

## Créditos

Proyecto de Wenceslao José Villegas. Parte de los datos de referencia (`datos/referencia/paises_clubes.csv`) y la descarga de pases vienen del trabajo hecho con Julio Esteban Robinson y Rodrigo Toledo en el Taller de Ciencia de Datos (UNSTA, 2026).
