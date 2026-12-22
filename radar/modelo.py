"""Paso 2: calcula la proyección de cada jugador y mide si acierta.

Pregunta: ¿qué jugadores de esta temporada se van a ir a Primera o al exterior en la siguiente?
Cada temporada se puntúa con un modelo entrenado en OTRA temporada, para no hacer trampa.

Uso:  python -m radar.modelo
"""
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from . import config
from .carga import motor

VARIABLES = ["edad", "edad_lejos_24", "participacion_relativa"]
VUELTAS = {"Return from loan", "Back from Loan"}


def edad_en(fecha_nacimiento, temporada):
    fin = pd.to_datetime(temporada.astype(str) + "-12-31")
    return (fin - pd.to_datetime(fecha_nacimiento)).dt.days / 365.25


def referencias():
    paises = pd.read_csv(config.REFERENCIA / "paises_clubes.csv").set_index("club_id")["pais"].to_dict()
    primera = pd.read_csv(config.REFERENCIA / "clubes_primera.csv")
    return paises, primera


def destino_siguiente(jugador, pases, primera_ids, paises):
    """'Primera' o 'exterior' si se fue a un club así en la temporada siguiente. '' si no."""
    t = jugador["temporada"]
    p = pases[(pases["fecha"] >= f"{t}-12-01") & (pases["fecha"] <= f"{t + 1}-10-31") & ~pases["tipo"].isin(VUELTAS)]
    for club in p["club_llega_id"]:
        if pd.isna(club) or club == jugador["club_id"]:
            continue
        if club in primera_ids:
            return "Primera"
        if paises.get(int(club), "Argentina") not in ("Argentina", "REVISAR"):
            return "exterior"
    return ""


def esta_a_prestamo(jugador, pases):
    """Su última llegada al club fue como préstamo: el pase es de otro."""
    t = jugador["temporada"]
    p = pases[(pases["fecha"] >= f"{t - 1}-01-01") & (pases["fecha"] <= f"{t}-10-31") & (pases["club_llega_id"] == jugador["club_id"])]
    return bool(len(p) and p.iloc[-1]["tipo"] == "Loan")


def armar_muestra(jugadores, pases, paises, primera):
    """Jugadores con minutos suficientes, sus variables y lo que pasó después."""
    d = jugadores[jugadores["minutos"] >= config.MINUTOS_MINIMOS].copy()
    # Si el club entero ascendió, el jugador llegó a Primera sin que nadie lo contrate: no se cuenta
    ascendidos = {(f.temporada - 1, f.club_id) for f in primera[primera["recien_ascendido"] == 1].itertuples()}
    d = d[[(t, c) not in ascendidos for t, c in zip(d["temporada"], d["club_id"])]]
    d["edad"] = edad_en(d["fecha_nacimiento"], d["temporada"])
    d["edad_lejos_24"] = (d["edad"] - 24) ** 2
    grupo = d.groupby(["temporada", "posicion"])["participacion"]
    d["participacion_relativa"] = (d["participacion"] - grupo.transform("mean")) / grupo.transform("std")

    pases = pases.copy()
    pases["fecha"] = pases["fecha"].astype(str).str[:10]
    por_jugador = dict(list(pases.sort_values(["fecha", "pase_id"]).groupby("jugador_id")))
    vacio = pases.iloc[0:0]
    primera_ids = primera.groupby("temporada")["club_id"].agg(set).to_dict()
    filas = [(destino_siguiente(j, por_jugador.get(j["jugador_id"], vacio), primera_ids.get(j["temporada"] + 1, set()), paises),
              esta_a_prestamo(j, por_jugador.get(j["jugador_id"], vacio))) for _, j in d.iterrows()]
    d["destino"], d["a_prestamo"] = zip(*filas)
    d["se_fue"] = d["destino"] != ""
    return d.reset_index(drop=True)


def entrenar(muestra):
    # Los prestados no se usan para aprender: muchos "saltos" son vueltas al club dueño del pase
    m = muestra[~muestra["a_prestamo"]]
    return make_pipeline(StandardScaler(), LogisticRegression(C=0.5)).fit(m[VARIABLES], m["se_fue"])


def puntuar(muestra):
    """Puntúa cada temporada con un modelo entrenado en las demás."""
    partes = []
    for t in sorted(muestra["temporada"].unique()):
        actual = muestra[muestra["temporada"] == t].copy()
        actual["puntaje"] = entrenar(muestra[muestra["temporada"] != t]).predict_proba(actual[VARIABLES])[:, 1]
        actual["proyeccion"] = (actual["puntaje"].rank(pct=True) * 100).round().astype(int)
        partes.append(actual)
    return pd.concat(partes, ignore_index=True)


def evaluar(puntuada, cantidad=20):
    """Compara los primeros de la lista con el promedio, sin contar a los prestados."""
    filas = []
    for t, d in puntuada[~puntuada["a_prestamo"].astype(bool)].groupby("temporada"):
        d = d.sort_values("puntaje", ascending=False)
        filas.append({"temporada": t, "jugadores": len(d), "aciertos": int(d["se_fue"].head(cantidad).sum()), "elegidos": cantidad,
                      "tasa_elegidos": d["se_fue"].head(cantidad).mean(), "tasa_base": d["se_fue"].mean(),
                      "auc": roc_auc_score(d["se_fue"], d["puntaje"])})
    return pd.DataFrame(filas)


if __name__ == "__main__":
    engine = motor()
    muestra = armar_muestra(pd.read_sql("SELECT * FROM v_jugador_temporada", engine), pd.read_sql("SELECT * FROM pase", engine), *referencias())
    resultado = puntuar(muestra)
    salida = resultado[["jugador_id", "temporada", "a_prestamo", "puntaje", "proyeccion", "destino"]].copy()
    salida["a_prestamo"] = salida["a_prestamo"].astype(int)
    with engine.begin() as con:
        con.exec_driver_sql("DELETE FROM proyeccion")
        salida.to_sql("proyeccion", con, if_exists="append", index=False)
    print(evaluar(resultado).round(3).to_string(index=False))
