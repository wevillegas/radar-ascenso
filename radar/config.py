"""Rutas y parámetros del proyecto, todos en un solo lugar."""
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ENTRADA = Path(os.getenv("RADAR_ENTRADA", RAIZ / "datos" / "entrada"))
REFERENCIA = RAIZ / "datos" / "referencia"
# Sin configurar nada usa SQLite. Para PostgreSQL: DATABASE_URL=postgresql+psycopg2://usuario:clave@host/base
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{RAIZ / 'radar.db'}")

LIGA = 129               # Primera Nacional en API-Football
TEMPORADAS = [2022, 2023, 2024]  # las que están completas
MINUTOS_MINIMOS = 900    # 10 partidos completos
EDAD_MINIMA = 18         # no se muestran menores de edad
SAN_MARTIN = 485
SUELDO_MINIMO = 1_032_000  # básico mensual de AFA para Primera Nacional, 2026

POSICIONES = {"Goalkeeper": "Arquero", "Defender": "Defensor", "Midfielder": "Mediocampista", "Attacker": "Delantero"}
