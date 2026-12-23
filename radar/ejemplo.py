"""Genera datos de ejemplo inventados en datos/ejemplo/, con el mismo formato que los CSV de la API.

Sirven para probar el tablero sin clave de API-Football. Jugadores y clubes son inventados (salvo el nombre y el número
de San Martín de Tucumán); ningún dato sale de la API. Con la misma semilla siempre salen los mismos datos.

Uso:  python -m radar.ejemplo
"""
import numpy as np
import pandas as pd

from . import config

SEMILLA = 2026
CARPETA = config.RAIZ / "datos" / "ejemplo"
CLUBES = {config.SAN_MARTIN: "San Martin Tucuman", 90001: "Atlético Ribera", 90002: "Deportivo Los Molles", 90003: "Cerro Azul",
          90004: "Unión del Valle", 90005: "Sportivo Las Acacias", 90006: "Juventud Palmira", 90007: "Ferro del Sur",
          90008: "Defensores del Lago", 90009: "Central Laguna Verde", 90010: "Talleres Piedra Blanca", 90011: "Social Quebrada Honda"}
PLANTEL = {"Goalkeeper": 2, "Defender": 7, "Midfielder": 7, "Attacker": 5}      # 21 por club, unos 250 en total
TITULARES = {"Goalkeeper": 1, "Defender": 4, "Midfielder": 3, "Attacker": 3}
PESO_GOL = {"Goalkeeper": 0, "Defender": 0.4, "Midfielder": 1.2, "Attacker": 3}
AMARILLA = {"Goalkeeper": 0.03, "Defender": 0.18, "Midfielder": 0.15, "Attacker": 0.08}
NOMBRES = ["Agustín", "Bruno", "Ciro", "Dante", "Elías", "Fausto", "Gael", "Iván", "Joaquín", "Lautaro", "Mateo", "Nahuel",
           "Octavio", "Ramiro", "Santino", "Tobías", "Valentín", "Lisandro", "Benicio", "Thiago"]
APELLIDOS = ["Arrieta", "Bazán", "Cabral", "Danza", "Echenique", "Funes", "Gaitán", "Herrera", "Ibarra", "Juárez", "Ledesma",
             "Maidana", "Navarro", "Ojeda", "Paz", "Quinteros", "Roldán", "Sosa", "Tello", "Urquiza", "Villafañe", "Zárate"]
FALTANTES = (2023, 90007)     # a este club la "API" le pierde dos jugadores: muestra el aviso de datos incompletos


def fixture(clubes):
    """Todos contra todos, ida y vuelta (método del círculo)."""
    c, fechas = list(clubes), []
    for _ in range(len(c) - 1):
        fechas.append([(c[i], c[-1 - i]) for i in range(len(c) // 2)])
        c = [c[0], c[-1]] + c[1:-1]
    return fechas + [[(b, a) for a, b in f] for f in fechas]


def generar(rng):
    jugadores, i = [], 800001
    for club in CLUBES:
        for pos, n in PLANTEL.items():
            for _ in range(n):
                jugadores.append(dict(player_id=i, nombre_completo=f"{rng.choice(NOMBRES)} {rng.choice(APELLIDOS)}", posicion=pos, club_id=club,
                                      nivel=rng.lognormal(0, 0.6), fecha_nacimiento=f"{rng.integers(1986, 2005)}-{rng.integers(1, 13):02d}-{rng.integers(1, 29):02d}"))
                i += 1
    plantel = pd.DataFrame(jugadores).set_index("player_id")
    filas, partidos, pases = [], [], []
    for t in config.TEMPORADAS:
        # Mercado de verano: intercambios entre clubes del mismo puesto, así cada plantel sigue completo
        for _ in range(15):
            pos = rng.choice(list(PLANTEL))
            a, b = rng.choice(list(CLUBES), 2, replace=False)
            ja = rng.choice(plantel.index[(plantel["club_id"] == a) & (plantel["posicion"] == pos)])
            jb = rng.choice(plantel.index[(plantel["club_id"] == b) & (plantel["posicion"] == pos)])
            tipo = rng.choice(["Transfer", "Free", "Loan"], p=[0.5, 0.35, 0.15])
            for j, sale, llega in ((ja, a, b), (jb, b, a)):
                pases.append(dict(player_id=j, player_name=plantel.at[j, "nombre_completo"], fecha=f"{t}-01-{rng.integers(5, 28):02d}", tipo=tipo,
                                  club_salida_id=float(sale), club_salida=CLUBES[sale], club_llegada_id=float(llega), club_llegada=CLUBES[llega]))
                plantel.at[j, "club_id"] = llega
        stats = {j: dict(partidos=0, titular=0, minutos=0, goles=0, amarillas=0, rojas=0) for j in plantel.index}
        for n, fecha in enumerate(fixture(CLUBES), start=1):
            for local, visita in fecha:
                goles = {local: rng.poisson(1.3), visita: rng.poisson(1.0)}
                for club in (local, visita):
                    propios = plantel[plantel["club_id"] == club]
                    en_cancha = []
                    for pos, k in TITULARES.items():
                        p = propios[propios["posicion"] == pos]
                        en_cancha += list(rng.choice(p.index, k, replace=False, p=p["nivel"] / p["nivel"].sum()))
                    suplentes = rng.choice(propios.index.difference(en_cancha), 3, replace=False)
                    for j in en_cancha:
                        stats[j].update(partidos=stats[j]["partidos"] + 1, titular=stats[j]["titular"] + 1, minutos=stats[j]["minutos"] + 90)
                    for j, sale in zip(suplentes, rng.choice(en_cancha[1:], 3, replace=False)):   # el arquero no sale
                        m = int(rng.integers(10, 35))
                        stats[j].update(partidos=stats[j]["partidos"] + 1, minutos=stats[j]["minutos"] + m)
                        stats[sale]["minutos"] -= m
                    todos = en_cancha + list(suplentes)
                    peso = np.array([PESO_GOL[plantel.at[j, "posicion"]] * plantel.at[j, "nivel"] for j in todos])
                    for j in rng.choice(todos, goles[club], p=peso / peso.sum()):
                        stats[j]["goles"] += 1
                    for j in todos:
                        stats[j]["amarillas"] += rng.random() < AMARILLA[plantel.at[j, "posicion"]]
                        stats[j]["rojas"] += rng.random() < 0.01
                partidos.append(dict(partido_id=len(partidos) + 1, temporada=t, liga_id=config.LIGA, fecha=f"{pd.Timestamp(t, 2, 1) + pd.Timedelta(weeks=n):%Y-%m-%d}T20:00:00+00:00",
                                     estado="FT", instancia=f"Regular Season - {n}", local_id=local, local=CLUBES[local], visitante_id=visita,
                                     visitante=CLUBES[visita], goles_local=float(goles[local]), goles_visitante=float(goles[visita])))
        temporada = pd.DataFrame.from_dict(stats, orient="index").join(plantel)
        temporada = temporada[temporada["partidos"] > 0]
        if t == FALTANTES[0]:
            club = temporada[temporada["club_id"] == FALTANTES[1]]
            temporada = temporada.drop(club.nlargest(2, "titular").index)
        filas.append(temporada.reset_index(names="player_id").assign(temporada=t))
    j = pd.concat(filas)
    partes = j["nombre_completo"].str.split()
    j = j.assign(nombre=partes.str[0].str[0] + ". " + partes.str[-1], lugar_nacimiento=None, pais_nacimiento="Argentina", nacionalidad="Argentina",
                 altura=None, liga_id=float(config.LIGA), liga="Primera Nacional", club=j["club_id"].map(CLUBES), puntaje=None, asistencias=None,
                 goles_recibidos=None, remates=None, pases_clave=None, quites=None)
    columnas = ["player_id", "nombre", "nombre_completo", "fecha_nacimiento", "lugar_nacimiento", "pais_nacimiento", "nacionalidad", "altura",
                "temporada", "liga_id", "liga", "club_id", "club", "posicion", "partidos", "titular", "minutos", "puntaje", "goles", "asistencias",
                "goles_recibidos", "remates", "pases_clave", "quites", "amarillas", "rojas"]
    return j[columnas].astype({c: float for c in ["partidos", "titular", "minutos", "goles", "amarillas", "rojas"]}), pd.DataFrame(partidos), pd.DataFrame(pases)


if __name__ == "__main__":
    CARPETA.mkdir(parents=True, exist_ok=True)
    jugadores, partidos, pases = generar(np.random.default_rng(SEMILLA))
    jugadores.to_csv(CARPETA / "jugadores_temporada.csv", index=False)
    partidos.to_csv(CARPETA / "partidos.csv", index=False)
    pases.to_csv(CARPETA / "apifootball_transfers.csv", index=False)
    print(f"{jugadores['player_id'].nunique()} jugadores, {len(partidos)} partidos y {len(pases)} pases en {CARPETA}")
