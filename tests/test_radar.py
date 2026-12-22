"""Pruebas con datos inventados: no necesitan los archivos de la API."""
import pandas as pd
import pytest
from sqlalchemy import create_engine

from radar import informe, modelo
from radar.carga import guardar, preparar


def fila(jugador, club, minutos, **otros):
    base = dict(player_id=jugador, nombre_completo=f"Jugador  {jugador}", fecha_nacimiento="2000-12-31", nacionalidad="Argentina", temporada=2023,
                liga_id=129, club_id=club, club=f"Club {club}", posicion="Defender", partidos=2, titular=2, minutos=minutos, goles=1, amarillas=1, rojas=0)
    return {**base, **otros}


PASES = pd.DataFrame([dict(player_id=1, player_name="x", fecha="2024-01-10", tipo="Free", club_salida_id=10, club_salida="Club 10", club_llegada_id=50, club_llegada="Club 50")])


@pytest.fixture
def base():
    engine = create_engine("sqlite://")
    jugadores = pd.DataFrame([fila(1, 10, 180), fila(2, 10, 60), fila(2, 20, 120), fila(3, 10, 0), fila(4, 10, 90, liga_id=130)])
    partidos = pd.DataFrame([
        dict(partido_id=1, temporada=2023, local_id=10, visitante_id=20, goles_local=2, goles_visitante=1),
        dict(partido_id=2, temporada=2023, local_id=20, visitante_id=10, goles_local=0, goles_visitante=0),
        dict(partido_id=3, temporada=2023, local_id=20, visitante_id=10, goles_local=None, goles_visitante=None)])
    guardar(preparar(jugadores, partidos, PASES), engine)
    return engine


def test_goles_a_favor_y_en_contra(base):
    v = pd.read_sql("SELECT * FROM v_club_temporada", base).set_index("club_id")
    assert (v.loc[10, "partidos"], v.loc[10, "goles_favor"], v.loc[10, "goles_contra"]) == (2, 2, 1)   # el cancelado no cuenta


def test_jugador_en_dos_clubes_se_suma(base):
    v = pd.read_sql("SELECT * FROM v_jugador_temporada", base).set_index("jugador_id")
    assert list(v.index) == [1, 2]                                    # sin los de 0 minutos ni los de otra liga
    assert v.loc[2, "minutos"] == 180 and v.loc[2, "club_id"] == 20   # queda el club donde jugó más
    assert v.loc[2, "participacion"] == pytest.approx(1.0)
    assert v.loc[1, "nombre"] == "Jugador 1"


def pase(fecha, llega, tipo="Free"):
    return dict(fecha=fecha, club_llega_id=llega, tipo=tipo)


@pytest.mark.parametrize("pases, esperado", [
    ([pase("2024-01-10", 50)], "Primera"),
    ([pase("2024-01-10", 60)], "exterior"),
    ([pase("2024-01-10", 70)], ""),                         # otro club del ascenso
    ([pase("2024-01-10", 50, "Return from loan")], ""),     # volver de un préstamo no es un salto
    ([pase("2024-12-10", 50)], ""),                         # fuera de plazo
    ([pase("2024-01-10", 10)], ""),                         # sigue en el mismo club
])
def test_destino(pases, esperado):
    jugador = {"temporada": 2023, "club_id": 10}
    assert modelo.destino_siguiente(jugador, pd.DataFrame(pases), {50}, {60: "Chile"}) == esperado


def test_prestamo():
    jugador = {"temporada": 2023, "club_id": 10}
    assert modelo.esta_a_prestamo(jugador, pd.DataFrame([pase("2023-01-10", 10, "Loan")]))
    assert not modelo.esta_a_prestamo(jugador, pd.DataFrame([pase("2023-01-10", 10, "Loan"), pase("2023-07-10", 10, "Free")]))


def test_cada_temporada_se_puntua_sin_mirarse_a_si_misma():
    d = pd.DataFrame([dict(temporada=t, edad=20 + i, edad_lejos_24=(i - 4) ** 2, participacion_relativa=i / 10, a_prestamo=False, se_fue=i % 2 == 0)
                      for t in (2023, 2024) for i in range(12)])
    antes = modelo.puntuar(d)
    d.loc[d["temporada"] == 2024, "se_fue"] = [i > 5 for i in range(12)]     # cambio lo que pasó en 2024
    despues = modelo.puntuar(d)
    en_2024 = antes["temporada"] == 2024
    assert antes[en_2024]["puntaje"].tolist() == despues[en_2024]["puntaje"].tolist()      # su puntaje no cambia
    assert antes[~en_2024]["puntaje"].tolist() != despues[~en_2024]["puntaje"].tolist()


def test_alertas():
    j = pd.Series(dict(a_prestamo=1, edad=31.5, participacion=0.4, pct_disciplina=5, amarillas=12, rojas=2, cobertura=0.86, club="Club 10"))
    texto = " ".join(informe.alertas(j, 3))
    for parte in ["préstamo", "31 años", "menos de la mitad", "12 amarillas", "3 clubes", "faltan datos"]:
        assert parte in texto
