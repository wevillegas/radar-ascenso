"""Hace todos los pasos seguidos: carga, comparación y fichajes.

Uso:  python -m radar              datos reales de datos/entrada → radar.db (o DATABASE_URL)
      python -m radar --ejemplo    datos inventados de datos/ejemplo → radar_ejemplo.db
"""
import runpy
import sys

from . import config

if "--ejemplo" in sys.argv:
    config.ENTRADA, config.DATABASE_URL = config.EJEMPLO, config.EJEMPLO_URL

for paso in ["carga", "comparacion", "fichajes"]:
    print(f"--- {paso} ---")
    runpy.run_module(f"radar.{paso}", run_name="__main__")
