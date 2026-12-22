"""Paso 1: lee los CSV descargados y los guarda en la base de datos.

Uso:  python -m radar.carga
"""
import pandas as pd
from sqlalchemy import create_engine, text

from . import config

ARCHIVOS = ["jugadores_temporada.csv", "partidos.csv", "apifootball_transfers.csv"]


def motor():
    return create_engine(config.DATABASE_URL)


def leer_entrada(carpeta=None):
    carpeta = carpeta or config.ENTRADA
    faltan = [a for a in ARCHIVOS if not (carpeta / a).exists()]
    if faltan:
        raise SystemExit(f"Faltan archivos en {carpeta}: {', '.join(faltan)}. Mirá la sección 'Cómo usarlo' del README.")
    return [pd.read_csv(carpeta / a) for a in ARCHIVOS]


def correcciones(campo):
    """Errores conocidos de la API, corregidos a mano y con su motivo."""
    c = pd.read_csv(config.REFERENCIA / "correcciones.csv")
    return c[c["campo"] == campo]


def preparar(jugadores, partidos, pases):
    """Limpia las tres tablas y las separa como las pide sql/esquema.sql."""
    j = jugadores[(jugadores["liga_id"] == config.LIGA) & jugadores["temporada"].isin(config.TEMPORADAS) & (jugadores["minutos"] > 0)].copy()
    j["posicion"] = j["posicion"].map(config.POSICIONES)
    for c in correcciones("posicion").itertuples():
        j.loc[(j["player_id"] == c.jugador_id) & (j["temporada"] == c.temporada), "posicion"] = c.valor
    j["nombre_completo"] = j["nombre_completo"].str.split().str.join(" ")

    club = j[["club_id", "club"]].drop_duplicates("club_id").rename(columns={"club": "nombre"})
    jugador = (j.sort_values("temporada", ascending=False).drop_duplicates("player_id")
               [["player_id", "nombre_completo", "fecha_nacimiento", "nacionalidad"]]
               .rename(columns={"player_id": "jugador_id", "nombre_completo": "nombre"}))
    jugador["fecha_nacimiento"] = pd.to_datetime(jugador["fecha_nacimiento"]).dt.date

    numeros = ["partidos", "titular", "minutos", "goles", "amarillas", "rojas"]
    actuacion = j.rename(columns={"player_id": "jugador_id"})[["jugador_id", "club_id", "temporada", "posicion"] + numeros].copy()
    actuacion[numeros] = actuacion[numeros].fillna(0).astype(int)

    if "liga_id" in partidos:       # las descargas nuevas traen varias categorías
        partidos = partidos[partidos["liga_id"] == config.LIGA]
    partidos = partidos[partidos["temporada"].isin(config.TEMPORADAS)]
    # Un partido cancelado no tiene goles: no cuenta
    partido = partidos.dropna(subset=["goles_local", "goles_visitante"])[
        ["partido_id", "temporada", "local_id", "visitante_id", "goles_local", "goles_visitante"]].astype(int)

    pase = pases.rename(columns={"player_id": "jugador_id", "club_salida_id": "club_sale_id", "club_salida": "club_sale",
                                 "club_llegada_id": "club_llega_id", "club_llegada": "club_llega"})
    pase = pase[pase["jugador_id"].isin(jugador["jugador_id"])].copy()
    pase["fecha"] = pd.to_datetime(pase["fecha"]).dt.date
    for c in ["club_sale_id", "club_llega_id"]:
        pase[c] = pase[c].astype("Int64")
    pase = pase.sort_values(["jugador_id", "fecha"], kind="stable").reset_index(drop=True)
    pase["pase_id"] = pase.index + 1
    pase = pase[["pase_id", "jugador_id", "fecha", "tipo", "club_sale_id", "club_sale", "club_llega_id", "club_llega"]]
    return {"club": club, "jugador": jugador, "actuacion": actuacion, "partido": partido, "pase": pase}


def guardar(tablas, engine):
    esquema = (config.RAIZ / "sql" / "esquema.sql").read_text(encoding="utf-8")
    sin_comentarios = "\n".join(linea.split("--")[0] for linea in esquema.splitlines())
    with engine.begin() as con:   # o se guarda todo, o no se guarda nada
        for sentencia in sin_comentarios.split(";"):
            if sentencia.strip():
                con.execute(text(sentencia))
        for nombre, tabla in tablas.items():
            tabla.to_sql(nombre, con, if_exists="append", index=False, chunksize=1000)


if __name__ == "__main__":
    tablas = preparar(*leer_entrada())
    guardar(tablas, motor())
    for nombre, tabla in tablas.items():
        print(f"{nombre:<10} {len(tabla):>6} filas")
