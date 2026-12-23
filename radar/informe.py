"""Formatos, datos que completan a cada jugador y avisos que se puedan leer."""
import pandas as pd

from . import config
from . import evaluacion
from .comparacion import edad_en


def coma(numero, decimales=1):
    return f"{numero:.{decimales}f}".replace(".", ",")


def pesos(monto):
    return "$" + f"{monto:,.0f}".replace(",", ".")


def completar(jugadores):
    """Deja a los mayores de edad con minutos suficientes y agrega edad, minutos del año anterior y recomendación."""
    d = jugadores.copy()
    d["edad"] = edad_en(d["fecha_nacimiento"], d["temporada"])
    anterior = d[["jugador_id", "temporada", "participacion"]].assign(temporada=d["temporada"] + 1).rename(columns={"participacion": "minutos_anterior"})
    d = d.merge(anterior, on=["jugador_id", "temporada"], how="left")
    d = d[(d["minutos"] >= config.MINUTOS_MINIMOS) & (d["edad"] >= config.EDAD_MINIMA)].reset_index(drop=True)
    d["recomendacion"] = [evaluacion.recomendar(j)[0] for _, j in d.iterrows()]
    return d


def clubes_recientes(jugador, pases):
    """Clubes distintos a los que llegó en los dos años previos al cierre de la temporada."""
    t = jugador["temporada"]
    fecha = pases["fecha"].astype(str).str[:10]
    p = pases[(pases["jugador_id"] == jugador["jugador_id"]) & (fecha >= f"{t - 1}-01-01") & (fecha <= f"{t}-12-31")
              & ~pases["tipo"].isin(["Return from loan", "Back from Loan"])]
    return p["club_llega_id"].nunique()


def esta_a_prestamo(jugador, pases):
    """Su última llegada al club fue como préstamo: el pase es de otro."""
    t = jugador["temporada"]
    fecha = pases["fecha"].astype(str).str[:10]
    p = pases[(pases["jugador_id"] == jugador["jugador_id"]) & (pases["club_llega_id"] == jugador["club_id"])
              & (fecha >= f"{t - 1}-01-01") & (fecha <= f"{t}-10-31")].sort_values("fecha", kind="stable")
    return bool(len(p) and p.iloc[-1]["tipo"] == "Loan")


def avisos(j, cantidad_clubes=0, a_prestamo=False):
    """Lo que conviene saber antes de avanzar. No cambia la recomendación."""
    lista = []
    if a_prestamo:
        lista.append("Está a préstamo: hay que negociar con el club dueño del pase.")
    if cantidad_clubes >= 3:
        lista.append(f"Llegó a {cantidad_clubes} clubes distintos en dos años.")
    if j["edad"] < 26:
        lista.append(f"Tiene {int(j['edad'])} años: puede dejar valor de venta.")
    elif j["edad"] >= 30:
        lista.append(f"Tiene {int(j['edad'])} años: difícil venderlo después.")
    if pd.isna(j["minutos_anterior"]):
        lista.append("No jugó en la categoría el año anterior (o no hay datos): es una sola temporada.")
    lista.append("Calidad sin verificar: no hay datos de pases ni quites, hay que verlo jugar.")
    return lista
