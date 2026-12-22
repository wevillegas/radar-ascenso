"""Pruebas con datos inventados: no necesitan los archivos de la API."""
import pandas as pd
import pytest
from sqlalchemy import create_engine

from radar import fichajes, hallazgos, informe, nota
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


def test_los_pesos_suman_uno():
    assert all(sum(p.values()) == pytest.approx(1) for p in nota.PESOS.values())


@pytest.fixture
def notas():
    n = 11
    jugadores = pd.DataFrame(dict(jugador_id=range(n), temporada=2023, club_id=1, posicion="Delantero", minutos=[900 + 250 * i for i in range(n)],
                                  titular=[10 + 2 * i for i in range(n)], goles_90=[i / 20 for i in range(n)], tarjetas_90=0.2,
                                  participacion=[(900 + 250 * i) / 3420 for i in range(n)]))
    poco = jugadores.iloc[[-1]].assign(jugador_id=99, minutos=90, titular=1, goles_90=2.0, participacion=90 / 3420)   # dos goles en un partido
    clubes = pd.DataFrame(dict(temporada=2023, club_id=[1, 2], partidos=38, goles_favor=[50, 30], goles_contra=[30, 50]))
    return nota.calcular(pd.concat([jugadores, poco]), clubes).set_index("jugador_id")["nota"]


def test_mejor_rendimiento_mejor_nota(notas):
    assert notas[list(range(11))].is_monotonic_increasing
    assert notas.between(1, 10).all()


def test_con_pocos_minutos_la_nota_queda_cerca_del_promedio(notas):
    assert abs(notas[99] - 5.5) < 1 < notas[10] - 5.5


@pytest.mark.parametrize("participacion, puntaje, esperado", [
    (0.90, 8.4, "Muy bueno"), (0.40, 7.8, "Bueno"), (0.70, 7.0, "Bueno"), (0.60, 6.0, "Promedio"), (0.40, 4.9, "No funcionó"),
    (0.15, 7.0, "No funcionó"), (0.20, None, "No funcionó"), (0.60, None, "Sin datos"), (None, None, "Sin datos")])
def test_nivel(participacion, puntaje, esperado):
    assert fichajes.nivel(participacion, puntaje) == esperado


def test_origen():
    categorias = {(2022, 5): "Primera"}
    assert fichajes.origen(5, 2023, categorias, {}) == "Primera"
    assert fichajes.origen(5, 2024, categorias, {}) == "Otras o sin identificar"    # cuenta la categoría del año anterior
    assert fichajes.origen(9, 2023, categorias, {9: "Chile"}) == "Exterior"
    assert fichajes.origen(None, 2023, categorias, {}) == "Sin identificar"


def test_buscar_fichajes():
    pases = pd.DataFrame([pase(1), pase(1, "2023-01-15"),              # el mismo pase cargado dos veces
                          pase(2, tipo="Return from loan"), pase(3, "2023-07-10"), pase(4, llega=99), pase(5)])
    act = pd.DataFrame([dict(jugador_id=1, club_id=10, temporada=2023, posicion="Defensor", participacion=0.8, goles=1)])
    notas = pd.DataFrame([dict(jugador_id=1, club_id=10, temporada=2023, nota=8.0)])
    f = fichajes.buscar(pases, act, notas, pd.Series({1: "1998-01-01"}), {(2022, 50): "Primera"}, {}).set_index("jugador_id")
    assert sorted(f.index) == [1, 5]
    assert f.loc[1, "nivel"] == "Muy bueno" and f.loc[1, "origen"] == "Primera"
    assert f.loc[5, "nivel"] == "Sin datos"


def test_alertas():
    j = pd.Series(dict(dudoso=1, nota=8.0, nota_anterior=4.5, edad=31.5, participacion=0.4, posicion="Defensor", p_disciplina=0.05, amarillas=12, rojas=2,
                       cobertura=0.86, club="Club 10"))
    texto = " ".join(informe.alertas(j, 3, True))
    for parte in ["error conocido", "préstamo", "año excepcional", "31 años", "menos de la mitad", "12 amarillas", "3 clubes", "faltan datos", "verlo jugar"]:
        assert parte in texto


def test_hallazgos():
    sm = 485
    jug = pd.DataFrame([dict(jugador_id=i, temporada=t, nota=n, dudoso=d, club_id=sm if i == 1 else 10, cobertura=c)
                        for i, t, n, d, c in [(1, 2023, 5.0, 0, 0.86), (1, 2024, 6.0, 0, 0.96), (2, 2023, 7.0, 0, 1), (2, 2024, 8.0, 0, 1),
                                              (3, 2023, 4.0, 1, 1), (3, 2024, 9.0, 1, 1)]])
    fich = pd.DataFrame([dict(club_id=sm, participacion=0.6, edad=30), dict(club_id=sm, participacion=0.2, edad=24),
                         dict(club_id=sm, participacion=None, edad=25), dict(club_id=10, participacion=0.9, edad=31),
                         dict(club_id=10, participacion=0.1, edad=22), dict(club_id=10, participacion=0.7, edad=23)])
    h = hallazgos.calcular(jug, fich, sm)
    assert h["jugadores"] == 3 and h["temporadas"] == [2023, 2024] and h["refuerzos"] == 6 and h["refuerzos_sm"] == 3
    assert h["titulares_sm_n"] == 1 and h["con_datos_sm"] == 2 and h["titulares_sm"] == 0.5
    assert h["titulares_jovenes"] == 0.5 and h["titulares_mayores"] == 1.0
    assert h["correlacion_n"] == 2 and h["correlacion"] == pytest.approx(1.0)   # el dudoso no cuenta
    assert h["peor_cobertura_sm"] == (0.86, 2023)
