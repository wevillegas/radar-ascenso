# Decisiones y sus motivos

**1. Mínimo de 900 minutos para aparecer en el buscador.** Son 10 partidos completos. Con menos, dos partidos buenos cambian todo.

**2. La nota compara contra el mismo puesto y la misma temporada.** Un defensor no compite en goles con un delantero.

**3. Los pesos se fijaron antes de comparar la nota con evaluaciones externas.** Ajustarlos hasta que coincidan haría que la comparación no valga nada.

**4. Con pocos minutos la nota se acerca a 5,5.** La confianza es minutos / (minutos + 900): con 900 minutos, la mitad de la nota sale del jugador y la otra mitad del promedio.

**5. Las tarjetas pesan apenas 5%.** Con más peso, un titular indiscutido con muchas amarillas quedaba como mal fichaje.

**6. El rendimiento del equipo cuenta en la nota de cada jugador.** Es la única señal defensiva disponible. Tiene un costo: beneficia a un defensor flojo en un buen equipo.

**7. No hay predicción de rendimiento futuro.** La nota de 2023 casi no anticipa la de 2024 (0,05 en general; 0,22 en delanteros y 0,29 en arqueros). Mostrarla como pronóstico sería engañoso.

**8. Qué cuenta como refuerzo.** Llegadas entre diciembre y marzo, sin vueltas de préstamo. Si el mismo pase está cargado dos veces, se cuenta una.

**9. Niveles de los fichajes.** Muy bueno: nota de 7,5 o más y la mitad de los minutos. Bueno: 6,5 o más. Promedio: de 5 a 6,5. Los tres piden al menos el 35% de los minutos. No funcionó: el resto. El que se fue a mitad de año después de jugar poco cuenta como "no funcionó".

**10. La categoría de origen es la del año anterior al pase.** Un club que ascendió en diciembre todavía cuenta como de Primera Nacional.

**11. No se usan opiniones personales.** Todo sale de los datos.

**12. Los sueldos los carga el usuario.** No son públicos, y un número inventado se tomaría como cierto.

**13. No se muestran menores de 18 años.**

## Problemas conocidos de los datos

- **Clubes incompletos:** se comparan los titulares cargados con los esperados (11 por partido). Tienen menos del 95%: Almirante Brown 2024 (85%), San Martín de Tucumán 2023 (86%), Arsenal 2024 (93%), Defensores de Belgrano 2024 (93%), Patronato 2024 (94%) e Independiente Rivadavia 2023 (95%). La ficha avisa.
- **Refuerzos sin datos:** cuatro de San Martín no figuran en las estadísticas de la API. Emanuel Dening es uno, aunque jugó y convirtió en 2023.
- **Jugadores mezclados:** Matías Ignacio García y Ariel Matías García comparten número en la API. Quedan sin evaluar.
- **Puestos equivocados:** Gustavo Abregú figuraba como defensor. Está corregido en `datos/referencia/correcciones.csv`.
