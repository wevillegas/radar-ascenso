"""Resume en pocos números lo que muestran los datos. No calcula notas: solo cuenta y compara."""
import pandas as pd

TRAMOS = [0, 26, 29, 60]
NOMBRES_TRAMOS = ["Menos de 26", "26 a 28", "29 o más"]


def titulares_por_edad(refuerzos):
    """Parte de los refuerzos de cada tramo de edad que jugó la mitad de los minutos o más."""
    tramos = pd.cut(refuerzos["edad"], TRAMOS, right=False, labels=NOMBRES_TRAMOS)
    return (refuerzos["participacion"] >= 0.5).groupby(tramos, observed=True).mean()


def temporadas_seguidas(jugadores):
    """Misma persona en dos temporadas seguidas, las dos con minutos suficientes: columnas nota_antes y nota."""
    limpios = jugadores[jugadores["dudoso"] == 0]
    return limpios.merge(limpios.assign(temporada=limpios["temporada"] + 1)[["jugador_id", "temporada", "nota"]],
                         on=["jugador_id", "temporada"], suffixes=("", "_antes"))


def calcular(jugadores, fichajes, san_martin):
    """jugadores: salida de informe.completar (con nota y dudoso). fichajes: tabla fichaje."""
    con_datos = fichajes[fichajes["participacion"].notna()]
    propios = con_datos[con_datos["club_id"] == san_martin]
    resto = con_datos[con_datos["club_id"] != san_martin]
    por_edad = titulares_por_edad(resto)

    seguidos = temporadas_seguidas(jugadores)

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
        "correlacion": seguidos["nota"].corr(seguidos["nota_antes"]),
        "correlacion_n": len(seguidos),
        "peor_cobertura_sm": (cobertura_sm.min(), int(cobertura_sm.idxmin())) if len(cobertura_sm) else None,
    }
