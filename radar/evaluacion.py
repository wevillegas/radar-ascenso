"""Reglas para decidir a quién conviene ir a ver primero. Sin notas: cada recomendación viene con sus motivos.

Los umbrales están acá, con nombre, para poder discutirlos y cambiarlos en un solo lugar.
"""
import pandas as pd

# Recomendación
COBERTURA_MINIMA = 0.95    # parte de los titulares de su club que tiene cargados la API
MINUTOS_TITULAR = 0.65     # parte de los minutos de su equipo
TARJETAS_LIMITE = 0.15     # p_disciplina: a cuántos de su puesto supera en tener menos tarjetas
GOLES_DELANTERO = 0.50     # p_goles: a cuántos delanteros supera en goles cada 90

IR_A_VERLO = "Ir a verlo primero"
SEGUIRLO = "Seguirlo"
FALTAN_DATOS = "Faltan datos"
RECOMENDACIONES = [IR_A_VERLO, SEGUIRLO, FALTAN_DATOS]      # en este orden se listan

# Fichajes: cuánto jugó en su club nuevo
SE_AFIANZO, ALTERNO, JUGO_POCO = "Se afianzó", "Alternó", "Jugó poco"
SIN_MINUTOS = "Sin minutos"   # la API trae sus partidos y goles, pero no sus minutos
SIN_DATOS = "Sin datos"       # la API no lo tiene en el club, o su dato mezcla a dos personas
CON_MINUTOS = [SE_AFIANZO, ALTERNO, JUGO_POCO]
ETIQUETAS = CON_MINUTOS + [SIN_MINUTOS, SIN_DATOS]
MINUTOS_AFIANZADO = 0.50
MINUTOS_ALTERNO = 0.35

# Casos parecidos: minutos del año anterior
TRAMOS_ANTERIOR = [0, MINUTOS_ALTERNO, MINUTOS_TITULAR, float("inf")]
NOMBRES_TRAMOS = ["Menos del 35%", "Del 35 al 65%", "65% o más"]


def recomendar(j):
    """Devuelve (recomendación, motivos) para un jugador en una temporada."""
    if j["dudoso"] == 1 or j["cobertura"] < COBERTURA_MINIMA:
        motivos = []
        if j["dudoso"] == 1:
            motivos.append("La API tiene un error conocido con este jugador en esta temporada.")
        if j["cobertura"] < COBERTURA_MINIMA:
            motivos.append(f"A la API le faltan datos de {j['club']}: tiene cargados el {j['cobertura'] * 100:.0f}% de los titulares.")
        return FALTAN_DATOS, motivos

    a_favor, en_contra = [], []
    minutos = f"Jugó el {j['participacion'] * 100:.0f}% de los minutos de su equipo"
    if j["participacion"] >= MINUTOS_TITULAR:
        a_favor.append(f"{minutos}: fue titular casi siempre.")
    else:
        en_contra.append(f"{minutos}: menos del {MINUTOS_TITULAR * 100:.0f}%.")

    if j["posicion"] != "Arquero":
        tarjetas = f"{j['amarillas']:.0f} amarillas y {j['rojas']:.0f} rojas"
        if j["p_disciplina"] > TARJETAS_LIMITE:
            a_favor.append(f"No está entre los que más tarjetas reciben de su puesto ({tarjetas}).")
        else:
            en_contra.append(f"Está entre los que más tarjetas reciben de su puesto ({tarjetas}).")

    if j["posicion"] == "Delantero":
        goles = f"{j['goles']:.0f} goles, " + f"{j['goles_90']:.2f}".replace(".", ",") + " cada 90 minutos"
        if j["p_goles"] >= GOLES_DELANTERO:
            a_favor.append(f"Convierte igual o más que la mitad de los delanteros ({goles}).")
        else:
            en_contra.append(f"Convierte menos que la mitad de los delanteros ({goles}).")

    return (IR_A_VERLO, a_favor) if not en_contra else (SEGUIRLO, en_contra + a_favor)


def etiqueta_fichaje(participacion, partidos=None):
    """Cómo le fue a un refuerzo en su club nuevo, solo por los minutos que jugó. Sin minutos no se estima nada."""
    if pd.isna(participacion):
        return SIN_MINUTOS if partidos is not None and partidos > 0 else SIN_DATOS
    if participacion >= MINUTOS_AFIANZADO:
        return SE_AFIANZO
    if participacion >= MINUTOS_ALTERNO:
        return ALTERNO
    return JUGO_POCO


def tramo_anterior(participacion):
    """Nombre del tramo de minutos del año anterior (para buscar sus casos parecidos)."""
    return pd.cut(pd.Series([participacion]), TRAMOS_ANTERIOR, right=False, labels=NOMBRES_TRAMOS).iloc[0]


def casos_parecidos(fichajes):
    """Refuerzos con datos que el año anterior jugaron en la Primera Nacional (sin dudosos), agrupados por esos minutos.
    Para cada grupo: cuántos casos hay y cuántos jugaron la mitad de los minutos o más en su club nuevo."""
    f = fichajes[fichajes["participacion"].notna() & fichajes["minutos_anterior"].notna()]
    tramo = pd.cut(f["minutos_anterior"], TRAMOS_ANTERIOR, right=False, labels=NOMBRES_TRAMOS)
    jugaron = f["participacion"] >= MINUTOS_AFIANZADO
    t = jugaron.groupby(tramo, observed=False).agg(jugaron="sum", casos="count")
    t["parte"] = t["jugaron"] / t["casos"]
    return t


def mercados_casos(fichajes):
    """Mercados de verano que entran en los casos parecidos (los que tienen minutos del año anterior)."""
    f = fichajes[fichajes["participacion"].notna() & fichajes["minutos_anterior"].notna()]
    return sorted(int(t) for t in f["temporada"].unique())
