"""Pruebas con datos inventados: no necesitan los archivos de la API."""
import pandas as pd
import pytest
from sqlalchemy import create_engine

from radar import comparacion, config, evaluacion, fichajes, hallazgos, informe
from radar.carga import guardar, preparar


def fila(jugador, club, minutos, **otros):
    base = dict(player_id=jugador, nombre_completo=f"Jugador  {jugador}", fecha_nacimiento="2000-12-31", nacionalidad="Argentina", temporada=2023,
                liga_id=129, club_id=club, club=f"Club {club}", posicion="Defender", partidos=2, titular=2, minutos=minutos, goles=1, amarillas=1, rojas=0)
    return {**base, **otros}


def pase(jugador=1, fecha="2023-01-10", sale=50, llega=10, tipo="Free"):
    return dict(player_id=jugador, player_name=f"J. {jugador}", fecha=fecha, tipo=tipo, club_salida_id=sale, club_salida=f"Club {sale}",
                club_llegada_id=llega, club_llegada=f"Club {llega}")


@pytest.fixture
def base():
    engine = create_engine("sqlite://")
    jugadores = pd.DataFrame([fila(1, 10, 180), fila(2, 10, 60), fila(2, 20, 120), fila(3, 10, 0), fila(4, 10, 90, liga_id=130),
                              fila(5, 10, 90, temporada=2019), fila(6670, 20, 90)])
    comun = dict(temporada=2023, liga_id=129)
    partidos = pd.DataFrame([
        dict(partido_id=1, local_id=10, visitante_id=20, goles_local=2, goles_visitante=1, **comun),
        dict(partido_id=2, local_id=20, visitante_id=10, goles_local=0, goles_visitante=0, **comun),
        dict(partido_id=3, local_id=20, visitante_id=10, goles_local=None, goles_visitante=None, **comun),
        dict(partido_id=4, local_id=20, visitante_id=10, goles_local=5, goles_visitante=0, temporada=2023, liga_id=131)])
    guardar(preparar(jugadores, partidos, pd.DataFrame([pase()])), engine)
    return engine


def test_goles_a_favor_y_en_contra(base):
    v = pd.read_sql("SELECT * FROM v_club_temporada", base).set_index("club_id")
    assert (v.loc[10, "partidos"], v.loc[10, "goles_favor"], v.loc[10, "goles_contra"]) == (2, 2, 1)   # ni el cancelado ni el de otra liga


def test_jugador_en_dos_clubes_se_suma(base):
    v = pd.read_sql("SELECT * FROM v_jugador_temporada", base).set_index("jugador_id")
    assert list(v.index) == [1, 2, 6670]                              # sin los de 0 minutos, otra liga u otra temporada
    assert v.loc[2, "minutos"] == 180 and v.loc[2, "club_id"] == 20   # queda el club donde jugó más
    assert v.loc[2, "participacion"] == pytest.approx(1.0)
    assert v.loc[1, "nombre"] == "Jugador 1"


def test_se_aplican_las_correcciones(base):
    v = pd.read_sql("SELECT * FROM v_jugador_temporada", base).set_index("jugador_id")
    assert v.loc[6670, "posicion"] == "Mediocampista"                 # la API lo trae como defensor


def test_comparacion_con_los_de_su_puesto():
    n = 11
    jugadores = pd.DataFrame(dict(jugador_id=range(n), temporada=2023, club_id=1, posicion="Delantero", minutos=[900 + 250 * i for i in range(n)],
                                  titular=[10 + 2 * i for i in range(n)], goles_90=[i / 20 for i in range(n)], tarjetas_90=[0.5 - i / 40 for i in range(n)],
                                  participacion=[(900 + 250 * i) / 3420 for i in range(n)]))
    clubes = pd.DataFrame(dict(temporada=2023, club_id=[1], partidos=38))
    c = comparacion.calcular(jugadores, clubes).set_index("jugador_id")
    for medida in ["p_goles", "p_continuidad", "p_disciplina"]:     # más goles, más minutos y menos tarjetas: más alto
        assert c[medida].is_monotonic_increasing and c[medida].between(0, 1).all()
    assert "nota" not in c


def jugador(**otros):
    base = dict(dudoso=0, cobertura=1.0, club="Club 10", posicion="Delantero", participacion=0.80, p_disciplina=0.50, p_goles=0.60,
                amarillas=3, rojas=0, goles=10, goles_90=0.4)
    return pd.Series({**base, **otros})


@pytest.mark.parametrize("cambios, esperado", [
    ({}, "Ir a verlo primero"),
    ({"participacion": 0.65}, "Ir a verlo primero"), ({"participacion": 0.649}, "Seguirlo"),          # 65% de los minutos, justo en el límite
    ({"p_goles": 0.50}, "Ir a verlo primero"), ({"p_goles": 0.49}, "Seguirlo"),                      # mitad de los delanteros
    ({"p_disciplina": 0.15}, "Seguirlo"), ({"p_disciplina": 0.151}, "Ir a verlo primero"),            # tiene que ser mayor a 0,15
    ({"cobertura": 0.95}, "Ir a verlo primero"), ({"cobertura": 0.949}, "Faltan datos"),
    ({"dudoso": 1}, "Faltan datos"),
    ({"dudoso": 1, "participacion": 0.2}, "Faltan datos"),                                           # los datos se miran primero
    ({"posicion": "Defensor", "p_goles": 0.0}, "Ir a verlo primero"),                                # los goles solo cuentan en delanteros
    ({"posicion": "Arquero", "p_disciplina": 0.0}, "Ir a verlo primero"),                            # las tarjetas no cuentan en arqueros
])
def test_recomendar(cambios, esperado):
    recomendacion, motivos = evaluacion.recomendar(jugador(**cambios))
    assert recomendacion == esperado and motivos                    # siempre con motivos


def test_motivos_de_seguirlo_dicen_que_falta():
    _, motivos = evaluacion.recomendar(jugador(participacion=0.5, p_goles=0.2))
    texto = " ".join(motivos)
    assert "50%" in texto and "menos del 65%" in texto and "menos que la mitad" in texto


@pytest.mark.parametrize("participacion, esperado", [
    (0.90, "Se afianzó"), (0.50, "Se afianzó"), (0.499, "Alternó"), (0.35, "Alternó"), (0.349, "Jugó poco"), (0.0, "Jugó poco"), (None, "Sin datos")])
def test_etiqueta_fichaje(participacion, esperado):
    assert evaluacion.etiqueta_fichaje(participacion) == esperado


def test_sin_minutos_no_se_estiman():
    assert evaluacion.etiqueta_fichaje(None, 35) == "Sin minutos"     # tiene partidos, pero no minutos
    assert evaluacion.etiqueta_fichaje(None, 0) == "Sin datos"
    assert evaluacion.etiqueta_fichaje(0.6, 35) == "Se afianzó"       # si hay minutos, mandan los minutos


def test_casos_parecidos():
    f = pd.DataFrame(dict(minutos_anterior=[0.10, 0.349, 0.35, 0.649, 0.65, 0.90, 0.90, None, 0.5],
                          participacion=[0.60, 0.10, 0.50, 0.49, 0.80, 0.70, 0.20, 0.90, None]))
    c = evaluacion.casos_parecidos(f)
    assert c["casos"].tolist() == [2, 2, 3]                          # sin año anterior o sin datos en el club nuevo no cuentan
    assert c["jugaron"].tolist() == [1, 1, 2]                        # 0,50 cuenta como la mitad de los minutos
    assert c.loc["65% o más", "parte"] == pytest.approx(2 / 3)
    assert evaluacion.mercados_casos(f.assign(temporada=[2022] * 7 + [2023, 2024])) == [2022]   # solo los años que entran


def test_origen():
    categorias = {(2022, 5): "Primera", (2023, 7): "Primera"}
    assert fichajes.origen(5, 2023, categorias, {}) == "Primera"
    assert fichajes.origen(5, 2024, categorias, {}) == "Otras o sin identificar"    # cuenta la categoría del año anterior
    assert fichajes.origen(9, 2023, categorias, {9: "Chile"}) == "Exterior"
    assert fichajes.origen(None, 2023, categorias, {}) == "Sin identificar"
    assert fichajes.origen(5, 2022, categorias, {}) is None          # no hay categorías de 2021: no se adivina


def test_buscar_fichajes():
    pases = pd.DataFrame([pase(1), pase(1, "2023-01-15"),              # el mismo pase cargado dos veces
                          pase(2, tipo="Return from loan"), pase(3, "2023-07-10"), pase(4, llega=99), pase(5), pase(6)])
    act = pd.DataFrame([dict(jugador_id=1, club_id=10, temporada=2023, posicion="Defensor", participacion=0.8, partidos=30, goles=1),
                        dict(jugador_id=6, club_id=10, temporada=2023, posicion="Defensor", participacion=0.4, partidos=20, goles=0)])
    sin_minutos = pd.DataFrame([dict(jugador_id=5, club_id=10, temporada=2023, partidos=35, goles=15)])
    anteriores = pd.DataFrame([dict(jugador_id=1, temporada=2022, participacion=0.7, dudoso=0), dict(jugador_id=6, temporada=2022, participacion=0.9, dudoso=1)])
    f = fichajes.buscar(pases, act, anteriores, pd.Series({1: "1998-01-01"}), {(2022, 50): "Primera"}, {},
                         sin_minutos, dudosos={(6, 2023)}).set_index("jugador_id")
    assert sorted(f.index) == [1, 5, 6]
    assert f.loc[1, "etiqueta"] == "Se afianzó" and f.loc[1, "origen"] == "Primera" and f.loc[1, "minutos_anterior"] == 0.7
    assert f.loc[5, "etiqueta"] == "Sin minutos" and f.loc[5, "partidos"] == 35 and f.loc[5, "goles"] == 15 and pd.isna(f.loc[5, "participacion"])
    assert f.loc[6, "etiqueta"] == "Sin datos" and pd.isna(f.loc[6, "participacion"])   # dudoso: sus minutos mezclan a dos personas
    assert pd.isna(f.loc[6, "minutos_anterior"])                     # el año anterior dudoso no cuenta


def test_avisos():
    j = pd.Series(dict(edad=31.5, minutos_anterior=None))
    texto = " ".join(informe.avisos(j, 3, True))
    for parte in ["préstamo", "3 clubes", "31 años", "una sola temporada", "verlo jugar"]:
        assert parte in texto
    assert informe.avisos(pd.Series(dict(edad=27, minutos_anterior=0.8)))[-1].startswith("Calidad sin verificar")   # siempre está


def test_hallazgos():
    sm = 485
    jug = pd.DataFrame([dict(jugador_id=i, temporada=t, club_id=sm if i == 1 else 10, cobertura=c)
                        for i, t, c in [(1, 2023, 0.86), (1, 2024, 0.96), (2, 2023, 1), (2, 2024, 1), (3, 2024, 1)]])
    fich = pd.DataFrame([dict(club_id=sm, participacion=0.6, edad=30, minutos_anterior=0.7), dict(club_id=sm, participacion=0.2, edad=24, minutos_anterior=None),
                         dict(club_id=sm, participacion=None, edad=25, minutos_anterior=0.2), dict(club_id=10, participacion=0.9, edad=31, minutos_anterior=0.8),
                         dict(club_id=10, participacion=0.1, edad=22, minutos_anterior=0.1), dict(club_id=10, participacion=0.7, edad=23, minutos_anterior=None)])
    h = hallazgos.calcular(jug, fich, sm)
    assert h["jugadores"] == 3 and h["temporadas"] == [2023, 2024] and h["refuerzos"] == 6 and h["refuerzos_sm"] == 3
    assert h["titulares_sm_n"] == 1 and h["con_datos_sm"] == 2 and h["titulares_sm"] == 0.5
    assert h["titulares_jovenes"] == 0.5 and h["titulares_mayores"] == 1.0
    assert h["casos"]["casos"].tolist() == [1, 0, 2] and h["casos"]["jugaron"].tolist() == [0, 0, 2]
    assert h["peor_cobertura_sm"] == (0.86, 2023)


def test_validar_recomendacion():
    jug = pd.DataFrame([dict(jugador_id=1, temporada=2022, recomendacion="Ir a verlo primero"),
                        dict(jugador_id=2, temporada=2022, recomendacion="Ir a verlo primero"),
                        dict(jugador_id=3, temporada=2022, recomendacion="Seguirlo"),
                        dict(jugador_id=4, temporada=2023, recomendacion="Seguirlo")])     # año equivocado: no cuenta
    fich = pd.DataFrame(dict(jugador_id=[1, 2, 3, 4, 5, 3], temporada=[2023, 2023, 2023, 2023, 2023, 2024],
                             participacion=[0.50, 0.49, 0.80, 0.90, 0.90, None]))           # 5 no estaba en el buscador; el último no tiene minutos
    total, por_temporada = hallazgos.validar(jug, fich)
    assert total.loc["Ir a verlo primero", "jugaron"] == 1 and total.loc["Ir a verlo primero", "casos"] == 2   # 0,50 cuenta como la mitad
    assert total.loc["Seguirlo", "casos"] == 1 and total.loc["Faltan datos", "casos"] == 0
    assert por_temporada["temporada"].tolist() == [2023, 2023]


def test_datos_de_ejemplo():
    import numpy as np
    from radar import carga, ejemplo
    jugadores, partidos, pases = ejemplo.generar(np.random.default_rng(ejemplo.SEMILLA))
    otra_vez = ejemplo.generar(np.random.default_rng(ejemplo.SEMILLA))[0]
    pd.testing.assert_frame_equal(jugadores, otra_vez)                          # semilla fija: siempre lo mismo
    reales = pd.read_csv(ejemplo.CARPETA / "jugadores_temporada.csv", nrows=0).columns.tolist()
    assert jugadores.columns.tolist() == reales                                 # mismo formato que los CSV de la API
    assert sorted(jugadores["temporada"].unique()) == config.TEMPORADAS and jugadores["club_id"].nunique() == 12
    assert 200 <= jugadores["player_id"].nunique() <= 300 and config.SAN_MARTIN in set(jugadores["club_id"])
    assert set(jugadores["player_id"]).isdisjoint(carga.correcciones("dudoso")["jugador_id"])   # no choca con jugadores reales corregidos
    tablas = carga.preparar(jugadores, partidos, pases)                         # el mismo camino que los datos reales
    assert len(tablas["actuacion"]) > 0 and len(tablas["partido"]) == len(partidos) and len(tablas["pase"]) == len(pases)


def test_app_usa_ejemplo_solo_sin_base(monkeypatch, tmp_path):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setattr(config, "RAIZ", tmp_path)
    assert config.usar_ejemplo()                                                # sin radar.db: datos de ejemplo
    (tmp_path / "radar.db").touch()
    assert not config.usar_ejemplo()                                            # con radar.db: los reales
    monkeypatch.setenv("DATABASE_URL", "sqlite://")
    (tmp_path / "radar.db").unlink()
    assert not config.usar_ejemplo()                                            # DATABASE_URL manda
