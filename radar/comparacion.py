"""Paso 2: compara a cada jugador con los de su puesto y su temporada.

No pone notas: guarda a qué parte de los de su puesto supera en goles cada 90, continuidad y tarjetas,
y marca los datos con un error conocido de la API.

Uso:  python -m radar.comparacion
"""
import pandas as pd

from . import config
from .carga import correcciones, motor


def edad_en(fecha_nacimiento, temporada):
    fin = pd.to_datetime(temporada.astype(str) + "-12-31")
    return (fin - pd.to_datetime(fecha_nacimiento)).dt.days / 365.25


def supera_a(valores, referencia):
    """Parte de la referencia (0 a 1) a la que supera cada valor. Los empates cuentan la mitad."""
    return valores.map(lambda v: ((referencia < v).mean() + (referencia <= v).mean()) / 2)


def calcular(jugadores, clubes):
    d = jugadores.merge(clubes[["temporada", "club_id", "partidos"]].rename(columns={"partidos": "partidos_equipo"}), on=["temporada", "club_id"])
    d["presencia"] = (d["participacion"] + (d["titular"] / d["partidos_equipo"]).clip(upper=1)) / 2

    partes = []
    for _, g in d.groupby(["temporada", "posicion"]):
        g = g.copy()
        ref = g[g["minutos"] >= config.MINUTOS_MINIMOS]     # se compara contra los que jugaron lo suficiente
        g["p_goles"] = supera_a(g["goles_90"], ref["goles_90"])
        g["p_continuidad"] = supera_a(g["presencia"], ref["presencia"])
        g["p_disciplina"] = supera_a(-g["tarjetas_90"], -ref["tarjetas_90"])   # más alto = menos tarjetas
        partes.append(g)
    d = pd.concat(partes, ignore_index=True)
    dudosos = {(c.jugador_id, c.temporada) for c in correcciones("dudoso").itertuples()}
    d["dudoso"] = [int(k in dudosos) for k in zip(d["jugador_id"], d["temporada"])]
    return d


if __name__ == "__main__":
    engine = motor()
    d = calcular(pd.read_sql("SELECT * FROM v_jugador_temporada", engine), pd.read_sql("SELECT * FROM v_club_temporada", engine))
    with engine.begin() as con:
        con.exec_driver_sql("DELETE FROM comparacion")
        d[["jugador_id", "temporada", "p_goles", "p_continuidad", "p_disciplina", "dudoso"]].to_sql("comparacion", con, if_exists="append", index=False)
    print(f"{len(d)} jugadores comparados")
