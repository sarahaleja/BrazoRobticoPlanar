# Validación final

P1: reconstrucción float32 de 1079 transiciones de 15 episodios, recompensas redondeadas. P2 y P3: últimas exportaciones completas de 1155 filas por objetivo. Las tres tablas se almacenan como constantes y se copian a SRAM al seleccionar objetivo. RUN P1, RUN P2 y RUN P3 recargan la política original y ejecutan greedy desde 90,90. ARM antes de RUN. Monitor 115200, nueva línea. No requiere entrenamiento adicional. Verificar visualmente cada llegada; no se garantiza éxito ni convergencia. Firmware no compilado ni probado físicamente. Mantener supervisión y corte de alimentación accesible; el arranque mueve a HOME como en el original.

## Actualización de estado (2026-12-09)

Compila para ESP32 en la integración continua (flujo `firmware`). El equipo informa que lo ensayó en el robot el 2026-12-09, pero no se conservó el registro serial; ver `07_validacion/resultados/validacion_final/README.md`. El texto anterior se conserva como registro histórico.
