# Decisiones y sus motivos

**1. Mínimo de 900 minutos para aparecer en el buscador.** Son 10 partidos completos. Con menos, dos partidos buenos cambian todo.

**2. Se sacó la nota de 1 a 10.** Casi no se repetía de un año al otro (0,05 en 284 jugadores) y se parecía poco a los puntajes de La Gaceta (0,3 en 26 casos). Un número con decimales daba una precisión que no tenía. En su lugar, cada ficha dice a quién ir a ver primero y por qué.

**3. La recomendación sale de reglas con motivos, no de una fórmula con pesos.** Están en `radar/evaluacion.py`, con los umbrales como constantes con nombre:
- *Faltan datos* si la API marcó un error en el jugador o a su club le falta más del 5% de los titulares (cobertura menor a 0,95).
- *Ir a verlo primero* si jugó el 65% de los minutos o más, no está entre el 15% con más tarjetas de su puesto (no se aplica a arqueros) y, si es delantero, supera en goles cada 90' a la mitad de los delanteros.
- *Seguirlo* en los demás casos.
Cualquiera puede comprobar un motivo mirando los números de la ficha.

**4. Las comparaciones son contra el mismo puesto y la misma temporada.** Un defensor no compite en goles con un delantero. Se compara contra los que jugaron 900 minutos o más.

**5. El equipo es contexto, no parte de la evaluación.** Antes beneficiaba a un defensor flojo en un buen equipo. Ahora se muestra aparte: la parte de los goles del equipo que hizo un delantero o los goles que recibió el equipo de un arquero, aclarando que es un dato del equipo.

**6. Edad, préstamo y cambios de club son avisos.** Se muestran siempre, pero no cambian la recomendación: son cosas para negociar o revisar, no para descartar.

**7. Casos parecidos, en vez de predicción.** Se toman los refuerzos con datos que el año anterior jugaron en la Primera Nacional (sin los marcados como dudosos) y se agrupan por los minutos de ese año: menos del 35%, del 35 al 65% y 65% o más. Se muestra qué parte jugó la mitad o más en su club nuevo, siempre con la cantidad de casos. Describe a un grupo, no es la probabilidad de un jugador, y mide si jugaron, no si jugaron bien. Entran los mercados de 2023 y 2024: para los de 2022 harían falta los minutos de 2021.

| Jugó el año anterior | 2023 | 2024 | Juntos |
|---|---|---|---|
| Menos del 35% | 32 de 115 (28%) | 32 de 112 (29%) | 64 de 227 (28%) |
| Del 35 al 65% | 48 de 103 (47%) | 34 de 101 (34%) | 82 de 204 (40%) |
| 65% o más | 39 de 65 (60%) | 35 de 55 (64%) | 74 de 120 (62%) |

Cada celda: cuántos jugaron la mitad de los minutos o más en su club nuevo, sobre cuántos casos hay. El grupo del medio cambia bastante de un año al otro: con estos tamaños, las diferencias chicas no significan mucho.

**7b. Validación: ¿los recomendados juegan más?** Para cada refuerzo con minutos se busca la recomendación que tenía el año anterior al pase, si ese año aparecía en el buscador (900 minutos o más). Después se mira qué parte jugó la mitad de los minutos o más en su club nuevo (`hallazgos.validar`).

| Recomendación del año anterior | 2023 | 2024 | Juntos |
|---|---|---|---|
| Ir a verlo primero | 27 de 44 (61%) | 25 de 39 (64%) | 52 de 83 (63%) |
| Seguirlo | 49 de 117 (42%) | 51 de 136 (38%) | 100 de 253 (40%) |
| Faltan datos | 21 de 35 (60%) | 1 de 7 (14%) | 22 de 42 (52%) |

Las reglas se fijaron antes de sumar 2022. Los fichajes de 2023 usan la recomendación de 2022, que nunca se miró al elegir los umbrales: sirven como prueba con datos no usados, y dan casi lo mismo que 2024. Mide si jugaron, no si jugaron bien: un titular puede jugar mucho y rendir poco. «Faltan datos» no es un grupo parejo (depende de qué club tenía huecos en la API), por eso cambia tanto entre años.

**8. Qué cuenta como refuerzo.** Llegadas entre diciembre y marzo, sin vueltas de préstamo. Si el mismo pase está cargado dos veces, se cuenta una.

**9. Etiquetas de los fichajes, solo por minutos.** Se afianzó: jugó el 50% de los minutos o más. Alternó: del 35 al 50%. Jugó poco: menos del 35%. Sin minutos: la API trae sus partidos y goles en el club, pero no sus minutos (Dening y Bucca en San Martín 2023); se muestran sus partidos y goles, los minutos no se estiman y no cuentan en los porcentajes. Sin datos: la API no lo tiene en el club, o el jugador está marcado como dudoso porque sus minutos mezclan a dos personas (M. García 2024). Dicen si jugó, no si jugó bien.

**10. La categoría de origen es la del año anterior al pase.** Un club que ascendió en diciembre todavía cuenta como de Primera Nacional. No hay categorías de 2021, así que los refuerzos de 2022 quedan sin categoría de origen y «De dónde vienen» usa solo 2023 y 2024.

**11. No se usan opiniones personales.** Todo sale de los datos.

**11b. Datos de ejemplo inventados.** `python -m radar.ejemplo` genera tres temporadas, 12 clubes y unos 250 jugadores ficticios con semilla fija, con el mismo formato que los CSV de la API. No sale nada de la API: así cualquiera puede probar el tablero sin clave, y los datos reales siguen sin subirse. Se cargan en `radar_ejemplo.db` y la app los avisa arriba.

**12. Los sueldos los carga el usuario.** No son públicos, y un número inventado se tomaría como cierto.

**13. No se muestran menores de 18 años.**

## Problemas conocidos de los datos

- **Clubes incompletos:** se comparan los titulares cargados con los esperados (11 por partido). Tienen menos del 95%: Agropecuario 2022 (83%), Almirante Brown 2024 (85%), San Martín de Tucumán 2023 (86%), San Martín de San Juan 2022 (91%), Tristán Suárez 2022 (92%), San Telmo 2022 (93%), Atlético Mitre 2022 (93%), Arsenal 2024 (93%), Temperley 2022 (93%), Defensores de Belgrano 2024 (93%), Patronato 2024 (94%), Santamarina 2022 (94%), Independiente Rivadavia 2022 (94%) e Independiente Rivadavia 2023 (95%). La ficha avisa.
- **Refuerzos sin minutos:** cinco de San Martín no tienen minutos en la API. Dening (35 partidos, 15 goles) y Bucca (29 partidos, 3 goles) en 2023 tienen partidos y goles, y se muestran así; los otros tres no tienen datos.
- **Jugadores mezclados:** Matías Ignacio García y Ariel Matías García comparten número en la API. Quedan sin evaluar.
- **Puestos equivocados:** Gustavo Abregú figuraba como defensor. Está corregido en `datos/referencia/correcciones.csv`.
