---
name: verificar-firmware
description: Compila el firmware ESP32 con PlatformIO y ejecuta pruebas nativas (lógica Q-Learning, indexación, cinemática). Usar tras cambios en 06_firmware/ antes de un commit.
---
**Procedimiento:** `cd 06_firmware && pio run -e esp32dev 2>&1 | tail -15` (solo resumen RAM/Flash) y `pio test -e native`. Comparar indexación y constantes con Python (`05_simulacion/tests/test_paridad.py`).
**Restricción:** "compila" ≠ "funciona físicamente"; registrar las verificaciones físicas pendientes. No volcar logs completos al contexto.
**Salida:** resumen (RAM %, Flash %, pruebas pasadas) en el PR o en `estado_proyecto.md`.
