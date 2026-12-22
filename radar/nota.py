"""Paso 2: pone una nota de 1 a 10 a cada jugador por temporada.

Compara al jugador con los de su puesto y su temporada. Cuenta cómo le fue, no cómo le va a ir.

Uso:  python -m radar.nota
"""
import pandas as pd

from . import config
from .carga import correcciones, motor

# Cuánto pesa cada cosa según el puesto. Se fijaron antes de comparar la nota con evaluaciones externas.
PESOS = {
    "Delantero":     {"goles": 0.50, "continuidad": 0.35, "equipo": 0.10, "disciplina": 0.05},
    "Mediocampista": {"goles": 0.20, "continuidad": 0.60, "equipo": 0.15, "disciplina": 0.05},
    "Defensor":      {"goles": 0.05, "continuidad": 0.60, "equipo": 0.30, "disciplina": 0.05},
    "Arquero":       {"goles": 0.00, "continuidad": 0.40, "equipo": 0.60, "disciplina": 0.00},
}
PROMEDIO = 5.5


def edad_en(fecha_nacimiento, temporada):
    fin = pd.to_datetime(temporada.astype(str) + "-12-31")
    return (fin - pd.to_datetime(fecha_nacimiento)).dt.days / 365.25


def supera_a(valores, referencia):
    """Parte de la referencia (0 a 1) a la que supera cada valor. Los empates cuentan la mitad."""
    return valores.map(lambda v: ((referencia < v).mean() + (referencia <= v).mean()) / 2)


def calcular(jugadores, clubes):
    clubes = clubes.copy()
    clubes["dif_gol"] = (clubes["goles_favor"] - clubes["goles_contra"]) / clubes["partidos"]
    por_temporada = clubes.groupby("temporada")
    clubes["equipo_ataque"] = por_temporada["dif_gol"].rank(pct=True)
    clubes["equipo_defensa"] = (clubes["goles_contra"] / clubes["partidos"]).groupby(clubes["temporada"]).rank(pct=True, ascending=False)
    d = jugadores.merge(clubes[["temporada", "club_id", "partidos", "equipo_ataque", "equipo_defensa"]]
                        .rename(columns={"partidos": "partidos_equipo"}), on=["temporada", "club_id"])
    d["presencia"] = (d["participacion"] + (d["titular"] / d["partidos_equipo"]).clip(upper=1)) / 2

    partes = []
    for (_, puesto), g in d.groupby(["temporada", "posicion"]):
        g = g.copy()
        ref = g[g["minutos"] >= config.MINUTOS_MINIMOS]
        g["p_goles"] = supera_a(g["goles_90"], ref["goles_90"])
        g["p_continuidad"] = supera_a(g["presencia"], ref["presencia"])
        g["p_disciplina"] = supera_a(-g["tarjetas_90"], -ref["tarjetas_90"])
        g["p_equipo"] = g["equipo_defensa"] if puesto in ("Defensor", "Arquero") else g["equipo_ataque"]
        bruto = sum(peso * g[f"p_{cosa}"] for cosa, peso in PESOS[puesto].items())
        # Con pocos minutos la nota se acerca al promedio: dos partidos buenos no alcanzan para un 9
        confianza = g["minutos"] / (g["minutos"] + config.MINUTOS_MINIMOS)
        g["nota"] = (PROMEDIO + 9 * (bruto - 0.5) * confianza).clip(1, 10).round(1)
        partes.append(g)
    d = pd.concat(partes, ignore_index=True)
    dudosos = {(c.jugador_id, c.temporada) for c in correcciones("dudoso").itertuples()}
    d["dudoso"] = [int(k in dudosos) for k in zip(d["jugador_id"], d["temporada"])]
    return d


if __name__ == "__main__":
    engine = motor()
    d = calcular(pd.read_sql("SELECT * FROM v_jugador_temporada", engine), pd.read_sql("SELECT * FROM v_club_temporada", engine))
    with engine.begin() as con:
        con.exec_driver_sql("DELETE FROM nota")
        d[["jugador_id", "temporada", "nota", "p_goles", "p_continuidad", "p_equipo", "p_disciplina", "dudoso"]].to_sql(
            "nota", con, if_exists="append", index=False)
    print(f"{len(d)} notas guardadas")
