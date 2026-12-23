"""Paso 3: junta los refuerzos de cada mercado de verano y mira cómo les fue en su primer año.

Uso:  python -m radar.fichajes
"""
import pandas as pd

from . import config
from .carga import leer_entrada, motor
from .comparacion import edad_en
from .evaluacion import etiqueta_fichaje

VUELTAS = ["Return from loan", "Back from Loan"]
def origen(club_id, temporada, categorias, paises):
    """Categoría en la que jugó el club de origen el año anterior."""
    if pd.isna(club_id):
        return "Sin identificar"
    if paises.get(int(club_id), "Argentina") not in ("Argentina", "REVISAR"):
        return "Exterior"
    return categorias.get((temporada - 1, int(club_id)), "Otras o sin identificar")


def buscar(pases, actuaciones, anteriores, nacimientos, categorias, paises):
    """Una fila por refuerzo: llegadas entre diciembre y marzo, sin contar vueltas de préstamo.
    anteriores: minutos (participacion) de cada jugador por temporada en la Primera Nacional, con su marca de dudoso."""
    partes = []
    pases = pases.assign(fecha=pases["fecha"].astype(str).str[:10])
    for t in sorted(actuaciones["temporada"].unique()):
        clubes = set(actuaciones.loc[actuaciones["temporada"] == t, "club_id"])
        p = pases[(pases["fecha"] >= f"{t - 1}-12-01") & (pases["fecha"] <= f"{t}-03-31") & pases["club_llegada_id"].isin(clubes)
                  & ~pases["tipo"].isin(VUELTAS) & (pases["club_salida_id"] != pases["club_llegada_id"])]
        partes.append(p.sort_values("fecha", kind="stable").drop_duplicates(["player_id", "club_llegada_id"], keep="last").assign(temporada=t))
    f = pd.concat(partes).rename(columns={"player_id": "jugador_id", "player_name": "nombre", "club_llegada_id": "club_id", "club_salida": "club_origen"})
    f["club_id"] = f["club_id"].astype(int)
    f["origen"] = [origen(c, t, categorias, paises) for c, t in zip(f["club_salida_id"], f["temporada"])]
    f["a_prestamo"] = (f["tipo"] == "Loan").astype(int)
    f["edad"] = edad_en(f["jugador_id"].map(nacimientos), f["temporada"])
    f = f.merge(actuaciones[["jugador_id", "club_id", "temporada", "posicion", "participacion", "goles"]], on=["jugador_id", "club_id", "temporada"], how="left")
    # Minutos del año anterior en la categoría (para los casos parecidos). Un dato dudoso no cuenta
    limpios = anteriores[anteriores["dudoso"] == 0]
    f = f.merge(limpios[["jugador_id", "temporada", "participacion"]].assign(temporada=limpios["temporada"] + 1)
                .rename(columns={"participacion": "minutos_anterior"}), on=["jugador_id", "temporada"], how="left")
    f["etiqueta"] = f["participacion"].map(etiqueta_fichaje)
    return f[["temporada", "jugador_id", "nombre", "club_id", "club_origen", "origen", "a_prestamo", "edad", "posicion", "participacion", "goles",
              "minutos_anterior", "etiqueta"]]


if __name__ == "__main__":
    engine = motor()
    jugadores, _, pases = leer_entrada()
    actuaciones = pd.read_sql("SELECT a.*, CASE WHEN a.minutos > v.partidos * 90 THEN 1.0 ELSE a.minutos * 1.0 / (v.partidos * 90) END AS participacion "
                              "FROM actuacion a JOIN v_club_temporada v ON v.temporada = a.temporada AND v.club_id = a.club_id", engine)
    anteriores = pd.read_sql("SELECT v.jugador_id, v.temporada, v.participacion, c.dudoso FROM v_jugador_temporada v "
                             "JOIN comparacion c ON c.jugador_id = v.jugador_id AND c.temporada = v.temporada", engine)
    categorias = {(c.temporada, c.club_id): c.categoria for c in pd.read_csv(config.REFERENCIA / "clubes_categoria.csv").itertuples()}
    paises = pd.read_csv(config.REFERENCIA / "paises_clubes.csv").set_index("club_id")["pais"].to_dict()
    nacimientos = jugadores.dropna(subset=["fecha_nacimiento"]).drop_duplicates("player_id").set_index("player_id")["fecha_nacimiento"]
    f = buscar(pases, actuaciones, anteriores, nacimientos, categorias, paises)
    with engine.begin() as con:
        con.exec_driver_sql("DELETE FROM fichaje")
        f.to_sql("fichaje", con, if_exists="append", index=False)
    print(f"{len(f)} fichajes guardados")
