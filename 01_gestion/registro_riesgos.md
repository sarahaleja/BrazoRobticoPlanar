# Registro de riesgos

P = probabilidad, I = impacto (A/M/B).

| ID | Riesgo | P | I | Mitigación | Disparador |
|---|---|---|---|---|---|
| R-01 | Archivos de diseño (CAD, DXF, MDP, línea de trabajo) no disponibles en el entorno: la auditoría queda incompleta | A | A | Subirlos al repo (B-03) | Hoy |
| R-02 | Tiempo de entrenamiento físico mayor que el disponible | M | A | Medir tiempo por paso en G1; ε decreciente; priorizar 2 objetivos; D-07 | Paso > 0,4 s |
| R-03 | Error del SG90 (banda muerta, holgura) del orden del paso de 5° (9–16 mm en el efector): la cinemática directa no representa la pose real | A | A | Caracterizar el error angular (PROT-01); tolerancia y LDR coherentes (D-02); considerar el error en la discusión | Error > 2,5° |
| R-04 | LDR sensible a la iluminación ambiente (falsos positivos); al ir en la punta, la luz ambiente que recibe cambia con la pose | M | A | Lectura diferencial LED on/off (el ESP32 conmuta el LED del botón); umbral por ROC; capuchón en la LDR | FP > 5 % |
| R-11 | Cables de la LDR por el brazo (codo): tensión o enredo que frena el servo o cambia la lectura | M | M | Guiar el cable con holgura en el codo; verificar en todo el rango articular | G1 |
| R-05 | Caídas de tensión del servo que reinician el ESP32 (brownout) | M | A | Fuente 5 V/2 A separada, tierra común, capacitor 470–1000 µF en servos | Reinicios en G4 |
| R-06 | ADC2 del ESP32 inutilizable con WiFi; no linealidad del ADC | M | M | Usar pines de ADC1; calibrar | Diseño de conexiones |
| R-07 | P1/P3 inalcanzables con tolerancias pequeñas en la malla de 5° | A | M | Ver D-02 | Elección de ε_d |
| R-08 | Interpretación del docente sobre entrenamiento pre-cargado | M | A | D-07 (iii); consultar al docente | Antes de G5 |
| R-09 | Infraestructura (agentes, CI, Pages) consume tiempo del prototipo | M | M | Dejar la infraestructura cerrada en G0; Pages mínimo hasta G6 | > 0,5 día |
| R-10 | Repo público: exposición accidental de material del profesor o datos personales | B | A | `.gitignore` + CI `seguridad.yml` + regla de referencias | Cada push |
