# Radar del Ascenso

**English** · [Español](README.es.md)

A football scouting system for Argentina's second division (Primera Nacional), built around the needs of one club, San Martín de Tucumán. It tells a sporting director which players to go and watch first, with reasons anyone can check, builds shortlists by position and analyses how much each club's signings actually played.

![Search screen](docs/buscar.png)

*The app interface and the code are in Spanish, the language of its intended users.*

## What it does

- **Search** candidates by position and age, each with a recommendation and its reasons, a four-question player report and a comparison with San Martín's current players.
- **Build a shortlist** with your own salary estimates and check it against the budget.
- **Review San Martín's signings** against other clubs: minutes played, ages and where players come from.

## Key findings

Summer transfer windows of 2022, 2023 and 2024: 1,883 signings across the division, 50 of them by San Martín. A signing "settled in" if he played at least half of his new club's minutes in his first season.

- **Only 35% of signings settle in** at other clubs (1,613 with minutes data). At San Martín it is 29% (13 of 45), a sample small enough that part of the gap may be chance.
- **Players aged 29 or older played more** than those under 26: 42% vs 27% settled in.
- **San Martín signs from abroad twice as often** as the rest (22% vs 10%, 2023 and 2024 windows).
- **Previous playing time matters.** Of players who had played 65% or more of the minutes the year before, 62% (74 of 120) settled in, compared with 28% (64 of 227) of those below 35% (2023 and 2024 windows).
- **The recommendation holds up.** Of signings rated "go and watch first" the year before their move, 63% (52 of 83) settled in, compared with 40% (100 of 253) of those rated "follow". For 2023, with the rules fixed before the 2022 data was added: 61% (27 of 44) vs 42% (49 of 117).

All of this measures whether they played, not how well they played.

## Analysis notebook

[`notebooks/analisis.ipynb`](notebooks/analisis.ipynb) (in Spanish) answers three questions with charts and conclusions:

| Question | Answer |
|---|---|
| Does a player who played a lot settle in at his new club? | It helps a lot (62% vs 28%), but it is no guarantee. |
| Is one previous season enough? | Probably not: in 2024, players with heavy minutes only two years earlier settled in 62% of the time (15 of 24), vs 26% (29 of 110) for those with heavy minutes in neither year. One window only, so a signal to keep testing. |
| Which level should clubs sign from? | Primera Nacional (39%), top flight (38%) and abroad (34%) are close; other or unidentified origins are lower (25%). |

## How the recommendation works

There is no score. An earlier 1-to-10 rating was dropped because it barely repeated from one year to the next; each report now says whom to watch first and why. The rules live in [`radar/evaluacion.py`](radar/evaluacion.py) and apply in this order:

1. **Missing data** (*Faltan datos*): the source has a known error for the player, or his club is missing more than 5% of its starting line-ups.
2. **Go and watch first** (*Ir a verlo primero*): he played 65% or more of the minutes, is not among the 15% most booked in his position (not applied to goalkeepers) and, if a forward, scores at least as many goals per 90 minutes as half of the forwards.
3. **Follow** (*Seguirlo*): everyone else. The reasons say what was missing.

Age, loans and frequent club changes are shown as warnings and do not change the recommendation.

## Limitations

- It describes how a player did, not how he will do.
- The source has no assists, passes or tackles for this division, so quality has to be judged on the pitch.
- Injuries, salaries and coaching changes are not in the data.
- "Similar cases" describes a group of past signings; it is not an individual player's probability.

Design decisions and known data problems are documented in [`docs/decisiones.md`](docs/decisiones.md) (in Spanish).

## Architecture

```
API-Football → notebooks/ → radar/carga.py → database → radar/comparacion.py → radar/fichajes.py → app.py
                                              radar/evaluacion.py (rules)
```

| Path | Contents |
|---|---|
| `notebooks/` | Data download (Google Colab) and the signings analysis |
| `sql/esquema.sql` | Tables and views (totals by club and by player) |
| `radar/` | Cleaning and loading, position comparison, recommendation rules, signings and report text |
| `datos/referencia/` | Club divisions and countries, and hand-made corrections of source errors |
| `datos/ejemplo/` | Made-up data to try the app without an API key |
| `app.py`, `pantallas/` | Streamlit dashboard: home, search, shortlist and signings |
| `tests/` | Tests on made-up data, run by GitHub Actions |

**Stack:** Python · pandas · SQL (SQLite or PostgreSQL) · SQLAlchemy · Streamlit · Plotly · pytest · GitHub Actions

## Try it in 2 minutes

No API key needed: it runs on made-up sample data (fictional players and clubs, except San Martín). Requires Python 3.11 or newer.

Windows:
```
git clone https://github.com/wevillegas/radar-ascenso.git
cd radar-ascenso
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m radar --ejemplo
.venv\Scripts\python -m streamlit run app.py
```

macOS or Linux:
```
git clone https://github.com/wevillegas/radar-ascenso.git
cd radar-ascenso
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m radar --ejemplo
.venv/bin/python -m streamlit run app.py
```

The dashboard shows a banner saying the data is made up. The sample is generated with a fixed seed (`python -m radar.ejemplo`) and loaded into `radar_ejemplo.db`, apart from the real database.

Run the tests with `.venv\Scripts\python -m pytest -q` (or `.venv/bin/python -m pytest -q`).

## Using real data

1. Put these three files in `datos/entrada/`:
   - `jugadores_temporada.csv` and `partidos.csv`, produced by [`notebooks/descargar_datos_scouting.ipynb`](notebooks/descargar_datos_scouting.ipynb) with a free [API-Football](https://www.api-football.com) key.
   - `apifootball_transfers.csv`, produced by the notebook in [taller-datos-futbol](https://github.com/wevillegas/taller-datos-futbol).
2. Load the data with `python -m radar` and start the app with `python -m streamlit run app.py`.

SQLite is used by default (`radar.db`). For PostgreSQL, set `DATABASE_URL` (`postgresql+psycopg2://user:password@host/db`).

API-Football data is not included in this repository because its terms of use do not allow redistribution.

## Author

**Wenceslao José Villegas** · [Portfolio](https://wevillegas.vercel.app/) · [GitHub](https://github.com/wevillegas)

The club country table (`datos/referencia/paises_clubes.csv`) and the transfer download come from earlier work with Julio Esteban Robinson and Rodrigo Toledo in a university data science course (UNSTA, 2026).
