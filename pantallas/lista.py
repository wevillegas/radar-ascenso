"""Lista corta con sueldos y presupuesto. Todo vive en st.session_state: no se pierde al cambiar de pantalla."""
import pandas as pd
import streamlit as st

from radar import config, informe
from pantallas.comun import PAGINAS, cargar


def pesos(millones):
    """Las casillas trabajan en millones (12,5) para que no haya que tipear seis ceros; guardamos pesos."""
    return int(round(millones * 1_000_000))


def clave_sueldo(clave):
    return f"sueldo-{clave[0]}-{clave[1]}"


def pagina():
    datos, _, _ = cargar()
    lista = st.session_state.lista
    st.title("Lista corta")
    if not lista:
        st.info("Todavía no agregaste a nadie. Buscá un puesto, elegí un jugador y tocá «Agregar a la lista corta».", icon=":material/playlist_add:")
        if st.button("Buscar jugadores", type="primary", icon=":material/search:"):
            st.switch_page(PAGINAS["buscar"])
        return

    # Los sueldos que se acaban de tocar ya están en el estado de sus casillas: así el resumen de arriba está al día
    for clave in lista:
        if clave_sueldo(clave) in st.session_state:
            lista[clave] = pesos(st.session_state[clave_sueldo(clave)])
    jugadores = {clave: datos[(datos["jugador_id"] == clave[0]) & (datos["temporada"] == clave[1])].iloc[0] for clave in lista}
    resumen(list(lista.values()))

    st.header(f"{len(lista)} {'jugador' if len(lista) == 1 else 'jugadores'}")
    st.caption(f"Los sueldos no son públicos: cargá tu estimación. El básico de AFA para la categoría en 2026 es {informe.pesos(config.SUELDO_MINIMO)}.")
    filas = []
    for clave, j in jugadores.items():
        with st.container(border=True):
            c1, c2, c3 = st.columns([3, 2, 1], vertical_alignment="center")
            c1.html(f'<div class="nota-chica"><span class="nota-valor">{informe.coma(j["nota"])}</span><span class="nota-pie">'
                    f'<strong class="nombre">{j["nombre"]}</strong><br>{j["posicion"]} en {j["club"]}, {clave[1]}. {int(j["edad"])} años.</span></div>')
            sueldo = pesos(c2.number_input("Sueldo mensual estimado (millones de $)", min_value=0.0, value=lista[clave] / 1_000_000, step=0.5,
                                           format="%.2f", key=clave_sueldo(clave)))
            if c3.button("Quitar", icon=":material/close:", key=f"quitar-{clave}", width="stretch"):
                del lista[clave]
                st.rerun()
            lista[clave] = sueldo
            por_partido = sueldo * 12 / j["partidos"]
            if sueldo:
                st.caption(f"{informe.pesos(sueldo)} por mes. Si repite los {j['partidos']} partidos de {clave[1]}, cada uno costaría {informe.pesos(por_partido)}.")
        filas.append({"Jugador": j["nombre"], "Puesto": j["posicion"], "Club": j["club"], "Temporada": clave[1], "Edad": int(j["edad"]), "Nota": j["nota"],
                      "Sueldo mensual estimado": sueldo, "Costo por partido": round(por_partido)})

    st.download_button("Descargar la lista (CSV)", pd.DataFrame(filas).to_csv(index=False).encode("utf-8-sig"), "lista_corta.csv", "text/csv",
                       icon=":material/download:")
    st.caption("La lista se guarda mientras tengas abierta esta pestaña. Para conservarla, descargala.")


def resumen(sueldos):
    total, sin_sueldo = sum(sueldos), sueldos.count(0)
    with st.container(border=True):
        izq, der = st.columns([2, 3], gap="medium")
        presupuesto = pesos(izq.number_input("Presupuesto mensual para refuerzos (millones de $)", min_value=0.0,
                                             value=st.session_state.get("presupuesto", 20_000_000) / 1_000_000, step=1.0, format="%.1f",
                                             help="El valor inicial es un ejemplo. Poné el que corresponda."))
        st.session_state.presupuesto = presupuesto
        izq.caption(f"{informe.pesos(presupuesto)} por mes.")
        m1, m2 = der.columns(2)
        m1.metric("Total mensual", informe.pesos(total))
        m2.metric("Te sobra" if total <= presupuesto else "Te pasás por", informe.pesos(abs(presupuesto - total)))

        usado = total / presupuesto if presupuesto else 0
        texto = (f"Usás el {usado * 100:.0f}% del presupuesto" if total <= presupuesto
                 else f"Te pasás un {(usado - 1) * 100:.0f}% del presupuesto")
        st.html(f'<div class="presupuesto" role="img" aria-label="{texto}"><div class="presupuesto-usado{" excedido" if usado > 1 else ""}" '
                f'style="width:{min(usado, 1) * 100:.1f}%"></div></div><p class="presupuesto-texto">{texto}.</p>')
    if sin_sueldo:
        st.warning(f"Falta cargar el sueldo de {sin_sueldo} {'jugador' if sin_sueldo == 1 else 'jugadores'}: el total está incompleto.", icon=":material/warning:")
