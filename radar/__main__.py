"""Hace todos los pasos seguidos: carga, nota y fichajes.

Uso:  python -m radar
"""
import runpy

for paso in ["carga", "nota", "fichajes"]:
    print(f"--- {paso} ---")
    runpy.run_module(f"radar.{paso}", run_name="__main__")
