"""Hace todos los pasos seguidos: carga, comparación y fichajes.

Uso:  python -m radar
"""
import runpy

for paso in ["carga", "comparacion", "fichajes"]:
    print(f"--- {paso} ---")
    runpy.run_module(f"radar.{paso}", run_name="__main__")
