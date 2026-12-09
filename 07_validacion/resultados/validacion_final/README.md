# Validación final con `BrazoQLearningFinal`

**Fecha:** 9 de diciembre de 2026.
**Estado:** ensayo físico realizado según el equipo; **sin registro serial conservado**.

## Qué se sabe
- El firmware `06_firmware/BrazoQLearningFinal/BrazoQLearningFinal.ino`, con las tablas Q de `tablas_q.h`, compila para ESP32 en la integración continua.
- Las integrantes del equipo informan que lo cargaron y lo ensayaron en el robot.

## Qué no se sabe
- No hay líneas `PASO` ni `EPISODIO` de ese ensayo, así que no se pueden reportar pasos, lecturas ADC, retornos, distancias ni el resultado de `RUN P1`, `RUN P2` y `RUN P3`.
- Por eso este ensayo **no se usa como evidencia** en las métricas ni en la matriz de requisitos del sitio: el requisito de validación con el firmware final se mantiene como pendiente de validación.

## Para completar la evidencia
Repetir `ARM` → `RUN P1`, `HOME` → `RUN P2`, `HOME` → `RUN P3` (idealmente varias veces por objetivo) desde la consola de la pestaña Pruebas, §7, o desde el Monitor Serie a 115200 baud. Guardar el registro completo (botón «Descargar registro») en esta carpeta, sin editarlo.
