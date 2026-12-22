"""Convierte los números de un jugador en motivos y alertas que se puedan leer."""
import pandas as pd

from . import config
from .nota import edad_en


def coma(numero, decimales=1):
    return f"{numero:.{decimales}f}".replace(".", ",")


def pesos(monto):
    return "$" + f"{monto:,.0f}".replace(",", ".")


def completar(jugadores):
    """Deja a los mayores de edad con minutos suficientes y agrega edad y nota del año anterior."""
    d = jugadores.copy()
    d["edad"] = edad_en(d["fecha_nacimiento"], d["temporada"])
    anterior = d[["jugador_id", "temporada", "nota"]].assign(temporada=d["temporada"] + 1).rename(columns={"nota": "nota_anterior"})
    d = d.merge(anterior, on=["jugador_id", "temporada"], how="left")
    return d[(d["minutos"] >= config.MINUTOS_MINIMOS) & (d["edad"] >= config.EDAD_MINIMA)].reset_index(drop=True)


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


def motivos(j):
    lista = [f"Jugó el {j['participacion'] * 100:.0f}% de los minutos de su equipo ({j['partidos']:.0f} partidos)."]
    if j["posicion"] != "Arquero" and j["goles"] >= 3 and j["p_goles"] >= 0.75:
        lista.append(f"Hizo {j['goles']:.0f} goles: convierte más que el {j['p_goles'] * 100:.0f}% de los de su puesto.")
    if j["posicion"] in ("Arquero", "Defensor") and j["p_equipo"] >= 0.7:
        lista.append(f"Su equipo recibió {coma(j['gc_por_partido'], 2)} goles por partido, de los que menos (dato del equipo, no solo suyo).")
    if pd.notna(j["nota_anterior"]) and j["nota_anterior"] >= 6.5 and j["nota"] >= 6.5:
        lista.append(f"Es regular: el año anterior también tuvo buena nota ({coma(j['nota_anterior'])}).")
    if j["edad"] < 26:
        lista.append(f"Tiene {int(j['edad'])} años: puede dejar valor de venta.")
    return lista


def alertas(j, cantidad_clubes=0, a_prestamo=False):
    lista = []
    if j["dudoso"] == 1:
        lista.append("La API tiene un error conocido con este jugador: no uses su nota.")
    if a_prestamo:
        lista.append("Está a préstamo: hay que negociar con el club dueño del pase.")
    if pd.isna(j["nota_anterior"]):
        lista.append("Sin nota del año anterior en la categoría: es una sola temporada.")
    elif j["nota"] - j["nota_anterior"] >= 2:
        lista.append(f"El año anterior tuvo {coma(j['nota_anterior'])}: puede haber sido un año excepcional.")
    if j["edad"] >= 30:
        lista.append(f"Tiene {int(j['edad'])} años: difícil venderlo después.")
    if j["participacion"] < 0.5:
        lista.append("Jugó menos de la mitad de los minutos de su equipo.")
    if j["posicion"] != "Arquero" and j["p_disciplina"] <= 0.15:
        lista.append(f"Recibe muchas tarjetas: {j['amarillas']:.0f} amarillas y {j['rojas']:.0f} rojas.")
    if cantidad_clubes >= 3:
        lista.append(f"Llegó a {cantidad_clubes} clubes distintos en dos años.")
    if j["cobertura"] < 0.95:
        lista.append(f"A la API le faltan datos de {j['club']} en esta temporada: sus números pueden ser más altos.")
    lista.append("Calidad sin verificar: no hay datos de pases ni quites, hay que verlo jugar.")
    return lista
