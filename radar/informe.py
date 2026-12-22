"""Convierte los números de un jugador en motivos y alertas que se puedan leer."""
import pandas as pd

from . import config
from .modelo import edad_en


def coma(numero, decimales=1):
    return f"{numero:.{decimales}f}".replace(".", ",")


def pesos(monto):
    return "$" + f"{monto:,.0f}".replace(",", ".")


def completar(jugadores):
    """Agrega edad y percentiles: 90 = supera al 90% de los jugadores de su puesto con 900 minutos o más."""
    d = jugadores[jugadores["minutos"] >= config.MINUTOS_MINIMOS].copy()
    d["edad"] = edad_en(d["fecha_nacimiento"], d["temporada"])
    d = d[d["edad"] >= config.EDAD_MINIMA]
    grupo = d.groupby(["temporada", "posicion"])
    d["pct_participacion"] = grupo["participacion"].rank(pct=True) * 100
    d["pct_goles"] = grupo["goles_90"].rank(pct=True) * 100
    d["pct_disciplina"] = grupo["tarjetas_90"].rank(pct=True, ascending=False) * 100
    return d


def clubes_recientes(jugador, pases):
    """Clubes distintos a los que llegó en los dos años previos al cierre de la temporada."""
    t = jugador["temporada"]
    fecha = pases["fecha"].astype(str).str[:10]
    p = pases[(pases["jugador_id"] == jugador["jugador_id"]) & (fecha >= f"{t - 1}-01-01") & (fecha <= f"{t}-12-31")
              & ~pases["tipo"].isin(["Return from loan", "Back from Loan"])]
    return p["club_llega_id"].nunique()


def motivos(j):
    lista = [f"Jugó el {j['participacion'] * 100:.0f}% de los minutos de su equipo ({j['minutos']:.0f}')."]
    if j["edad"] < 26:
        lista.append(f"Tiene {int(j['edad'])} años: está en la edad en la que más jugadores dan el salto.")
    if j["posicion"] != "Arquero" and j["goles"] >= 3 and j["pct_goles"] >= 75:
        lista.append(f"Hizo {j['goles']:.0f} goles y convierte más que el {j['pct_goles']:.0f}% de los jugadores de su puesto.")
    if j["posicion"] in ("Arquero", "Defensor") and j["gc_por_partido"] < 0.8:
        lista.append(f"Su equipo recibió {coma(j['gc_por_partido'], 2)} goles por partido (dato del equipo, no solo suyo).")
    if j["pct_disciplina"] >= 75:
        lista.append("Recibe pocas tarjetas para su puesto.")
    return lista


def alertas(j, cantidad_clubes=0):
    lista = []
    if j["a_prestamo"] == 1:
        lista.append("Está a préstamo: hay que negociar con el club dueño del pase.")
    if j["edad"] >= 30:
        lista.append(f"Tiene {int(j['edad'])} años: baja probabilidad de venderlo después.")
    if j["participacion"] < 0.5:
        lista.append("Jugó menos de la mitad de los minutos de su equipo.")
    if j["pct_disciplina"] <= 15:
        lista.append(f"Recibe muchas tarjetas: {j['amarillas']:.0f} amarillas y {j['rojas']:.0f} rojas.")
    if cantidad_clubes >= 3:
        lista.append(f"Llegó a {cantidad_clubes} clubes distintos en dos años.")
    if j["cobertura"] < 0.95:
        lista.append(f"A la API le faltan datos de {j['club']} en esta temporada: sus números pueden ser más altos.")
    lista.append("Sin datos de asistencias, pases ni quites: hay que verlo jugar.")
    return lista
