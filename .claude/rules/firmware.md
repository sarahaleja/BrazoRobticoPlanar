---
paths:
  - "06_firmware/**"
  - "03_electronica/**"
---
# Firmware y electrónica
- Constantes solo desde `include/config.h` generado de `config/robot_params.json`; no hardcodear L1, L2, rangos, objetivos.
- Compatibilidad con Arduino IDE (exigencia del enunciado: "Arduino IDE/ESP-IDF"); PlatformIO solo como herramienta de build.
- Servos con alimentación externa 5 V/2 A, tierra común, desacoplo; ADC del ESP32 en pines ADC1 (ADC2 inutilizable con WiFi activo).
- Límites articulares saturados en software; parada segura por comando serial.
- Persistencia en flash (Preferences/NVS) solo por episodio o a demanda, nunca por paso.
- Reportar RAM/Flash libre medidos en la placa concreta. Compilar ≠ funcionar.
