"""Resume en pocos números lo que muestran los datos: solo cuenta y compara."""
import pandas as pd

from . import evaluacion

TRAMOS = [0, 26, 29, 60]    # edad
NOMBRES_TRAMOS = ["Menos de 26", "26 a 28", "29 o más"]


def titulares_por_edad(refuerzos):
    """Parte de los refuerzos de cada tramo de edad que jugó la mitad de los minutos o más."""
    tramos = pd.cut(refuerzos["edad"], TRAMOS, right=False, labels=NOMBRES_TRAMOS)
    return (refuerzos["participacion"] >= 0.5).groupby(tramos, observed=True).mean()


def calcular(jugadores, fichajes, san_martin):
    """jugadores: salida de informe.completar. fichajes: tabla fichaje."""
    con_datos = fichajes[fichajes["participacion"].notna()]
    propios = con_datos[con_datos["club_id"] == san_martin]
    resto = con_datos[con_datos["club_id"] != san_martin]
    por_edad = titulares_por_edad(resto)

    cobertura_sm = jugadores.loc[jugadores["club_id"] == san_martin].groupby("temporada")["cobertura"].first()
    return {
        "jugadores": jugadores["jugador_id"].nunique(),
        "temporadas": sorted(int(t) for t in jugadores["temporada"].unique()),
        "refuerzos": len(fichajes),
        "refuerzos_sm": int((fichajes["club_id"] == san_martin).sum()),
        "titulares_sm": (propios["participacion"] >= 0.5).mean(),
        "titulares_sm_n": int((propios["participacion"] >= 0.5).sum()),
        "con_datos_sm": len(propios),
        "titulares_resto": (resto["participacion"] >= 0.5).mean(),
        "con_datos_resto": len(resto),
        "titulares_jovenes": por_edad.get(NOMBRES_TRAMOS[0]),
        "titulares_mayores": por_edad.get(NOMBRES_TRAMOS[-1]),
        "casos": evaluacion.casos_parecidos(fichajes),
        "peor_cobertura_sm": (cobertura_sm.min(), int(cobertura_sm.idxmin())) if len(cobertura_sm) else None,
    }


def validar(jugadores, fichajes):
    """¿Sirvió la recomendación? Toma los refuerzos con minutos y busca la recomendación que tenían el año anterior al pase,
    solo si ese año aparecían en el buscador (jugadores: salida de informe.completar). Mide si jugaron, no si jugaron bien."""
    antes = jugadores[["jugador_id", "temporada", "recomendacion"]].drop_duplicates(["jugador_id", "temporada"])
    f = fichajes[fichajes["participacion"].notna()].merge(antes.assign(temporada=antes["temporada"] + 1), on=["jugador_id", "temporada"])
    f = f.assign(jugo=f["participacion"] >= evaluacion.MINUTOS_AFIANZADO)
    t = f.groupby(["temporada", "recomendacion"])["jugo"].agg(jugaron="sum", casos="count").reset_index()
    total = f.groupby("recomendacion")["jugo"].agg(jugaron="sum", casos="count").reindex(evaluacion.RECOMENDACIONES, fill_value=0)
    total["parte"] = total["jugaron"] / total["casos"]
    t["parte"] = t["jugaron"] / t["casos"]
    return total, t
