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

**7. Casos parecidos, en vez de predicción.** Se toman los refuerzos con datos que el año anterior jugaron en la Primera Nacional (sin los marcados como dudosos) y se agrupan por los minutos de ese año: menos del 35%, del 35 al 65% y 65% o más. Se muestra qué parte jugó la mitad o más en su club nuevo, siempre con la cantidad de casos. Describe a un grupo, no es la probabilidad de un jugador, y mide si jugaron, no si jugaron bien.

**8. Qué cuenta como refuerzo.** Llegadas entre diciembre y marzo, sin vueltas de préstamo. Si el mismo pase está cargado dos veces, se cuenta una.

**9. Etiquetas de los fichajes, solo por minutos.** Se afianzó: jugó el 50% de los minutos o más. Alternó: del 35 al 50%. Jugó poco: menos del 35%. Sin datos: la API no tiene sus minutos en el club. Dicen si jugó, no si jugó bien.

**10. La categoría de origen es la del año anterior al pase.** Un club que ascendió en diciembre todavía cuenta como de Primera Nacional.

**11. No se usan opiniones personales.** Todo sale de los datos.

**12. Los sueldos los carga el usuario.** No son públicos, y un número inventado se tomaría como cierto.

**13. No se muestran menores de 18 años.**

## Problemas conocidos de los datos

- **Clubes incompletos:** se comparan los titulares cargados con los esperados (11 por partido). Tienen menos del 95%: Almirante Brown 2024 (85%), San Martín de Tucumán 2023 (86%), Arsenal 2024 (93%), Defensores de Belgrano 2024 (93%), Patronato 2024 (94%) e Independiente Rivadavia 2023 (95%). La ficha avisa.
- **Refuerzos sin datos:** cuatro de San Martín no figuran en las estadísticas de la API. Emanuel Dening es uno, aunque jugó y convirtió en 2023.
- **Jugadores mezclados:** Matías Ignacio García y Ariel Matías García comparten número en la API. Quedan sin evaluar.
- **Puestos equivocados:** Gustavo Abregú figuraba como defensor. Está corregido en `datos/referencia/correcciones.csv`.
