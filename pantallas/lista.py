"""Lista corta con sueldos y presupuesto."""
import pandas as pd
import streamlit as st

from radar import config, informe
from pantallas.comun import barras, cargar, numero


def pagina():
    datos, _, _ = cargar()
    st.header("Lista corta y presupuesto")
    if not st.session_state.lista:
        st.info("Todavía no agregaste a nadie. Buscá un puesto, elegí un jugador y tocá «Agregar a la lista corta».")
        return
    presupuesto = st.number_input("Presupuesto mensual para refuerzos ($)", min_value=0, value=st.session_state.get("presupuesto", 20_000_000), step=1_000_000,
                                  help="El valor inicial es un ejemplo. Poné el que corresponda.")
    st.session_state.presupuesto = presupuesto
    st.caption(f"Los sueldos no son públicos: cargá tu estimación. El básico de AFA para la categoría en 2026 es {informe.pesos(config.SUELDO_MINIMO)}.")
    filas = []
    for clave, sueldo in list(st.session_state.lista.items()):
        j = datos[(datos["jugador_id"] == clave[0]) & (datos["temporada"] == clave[1])].iloc[0]
        c1, c2, c3 = st.columns([3, 2, 1], vertical_alignment="bottom")
        c1.markdown(f"**{j['nombre']}**  \n{j['posicion']} · {j['club']} {clave[1]} · {int(j['edad'])} años · nota {informe.coma(j['nota'])}")
        sueldo = c2.number_input("Sueldo mensual estimado ($)", min_value=0, value=sueldo, step=100_000, key=f"sueldo-{clave}")
        if c3.button("Quitar", key=f"quitar-{clave}", width="stretch"):
            del st.session_state.lista[clave]
            st.rerun()
        st.session_state.lista[clave] = sueldo
        por_partido = sueldo * 12 / j["partidos"]
        if sueldo:
            c1.caption(f"Si repite los {j['partidos']} partidos de {clave[1]}, cada uno costaría {informe.pesos(por_partido)}.")
        filas.append({"Jugador": j["nombre"], "Puesto": j["posicion"], "Club": j["club"], "Temporada": clave[1], "Edad": int(j["edad"]), "Nota": j["nota"],
                      "Sueldo mensual estimado": sueldo, "Costo por partido": round(por_partido)})
    st.divider()
    sueldos = [f["Sueldo mensual estimado"] for f in filas]
    total, sin_sueldo = sum(sueldos), sueldos.count(0)
    c1, c2, c3 = st.columns(3)
    c1.metric("Total mensual", informe.pesos(total))
    c2.metric("Presupuesto", informe.pesos(presupuesto))
    c3.metric("Te sobra" if total <= presupuesto else "Te pasás por", informe.pesos(abs(presupuesto - total)))
    if total > presupuesto:
        st.error("La lista supera el presupuesto.")
    if sin_sueldo:
        st.warning(f"Falta cargar el sueldo de {sin_sueldo} {'jugador' if sin_sueldo == 1 else 'jugadores'}: el total está incompleto.")
    st.download_button("Descargar la lista (CSV)", pd.DataFrame(filas).to_csv(index=False).encode("utf-8-sig"), "lista_corta.csv", "text/csv")
