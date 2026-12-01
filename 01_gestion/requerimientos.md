# Requerimientos consolidados (G0)

Fuentes: **ENU** = enunciado oficial (`REF-ENU-*`); **PROP** = configuración de referencia de la propietaria (sesión del 2026-12-01). Estado: Verificado / Provisional / Pendiente de validación / Inconsistente / Requiere decisión.

| ID | Requisito | Fuente | Criterio de aceptación | Estado |
|---|---|---|---|---|
| REQ-ALG-01 | Algoritmo de aprendizaje: Q-Learning tabular con ε-greedy | ENU p2 (ruta 1) + PROP | Código implementa la regla de REF-U2_3-p6; sin otros métodos | Verificado (restricción) |
| REQ-ALG-02 | Prohibida la cinemática inversa; cinemática directa solo para posición actual | ENU p1 | Auditoría de código sin IK (skill `auditar-modelo`) | Verificado (restricción) |
| REQ-ALG-03 | Tabla Q en SRAM del microcontrolador; manejo adecuado de memoria | ENU p2, rúbrica 3 | RAM medida en placa, margen ≥ 30 % | Pendiente |
| REQ-ALG-04 | Agente ejecutado de forma nativa en ESP32 | ENU p2 + PROP | Entrenamiento y decisión ocurren en el ESP32 (no en el PC) | Pendiente |
| REQ-MDP-01 | MDP formal: S, A, R, γ (y P) en el informe | ENU p2, rúbrica 1 (15 pts) | `04_modelado/MDP.md` auditado y aprobado | Pendiente |
| REQ-MDP-02 | Posición inicial fija | ENU p1 + PROP (q=(90°,150°)) | Repetibilidad medida de la pose inicial | Provisional |
| REQ-MDP-03 | Objetivo reposicionable; posición comunicada por cualquier medio | ENU p1 | Cambio de objetivo por serial sin reprogramar | Pendiente |
| REQ-HW-01 | Brazo planar 2GDL, eslabones de 8–12 cm | ENU p2 | L1 = L2 = 100 mm medidos ± tolerancia | Provisional |
| REQ-HW-02 | 2 servos SG90, alimentación 5 V/2 A | ENU p2 + PROP | Esquema verificado con hojas de datos | Pendiente |
| REQ-HW-03 | Detección de llegada con LED-LDR (**LDR en la punta del eslabón 2, LED en el botón**; corrección D-12) | ENU p2 + PROP | Umbral por caracterización (ROC); tasas FP/FN reportadas | Pendiente |
| REQ-HW-04 | Estabilidad mecánica y acople de servos | Rúbrica 2 (15 pts) | Holgura e histéresis medidas (G1) | Pendiente |
| REQ-EVA-01 | Curvas de **recompensa acumulada vs episodios** | Rúbrica 4 (15 pts) | Figuras SIMULADO y EXPERIMENTAL trazables | Pendiente |
| REQ-EVA-02 | Demostración: alcanzar **≥ 2** posiciones distintas del objetivo en 15 min | ENU p4, rúbrica 5 (20 pts) | Ensayo con los 4 objetivos; tasa de éxito medida | Pendiente |
| REQ-EVA-03 | Código embebido C/C++ (Arduino IDE/ESP-IDF) funcional y documentado | ENU p3–4 | Compila en Arduino IDE y PlatformIO; comentarios | Pendiente |
| REQ-INF-01 | Informe IEEE de **máx. 6 páginas** con código y gráficos de convergencia | ENU p4 | `pdfinfo` ≤ 6 pp | Pendiente |
| REQ-PROY-01 | Cuatro objetivos P1–P4 (mm, origen en el hombro) | PROP | Coordenadas verificadas contra el DXF y medición | Provisional |
| REQ-PROY-02 | Repositorio GitHub privado, trazable, sin autoría de IA | PROP | Hook + revisión de metadatos | Pendiente (bloqueo B-02) |
| REQ-PROY-03 | Material del profesor no publicado | PROP | `.gitignore` + regla `referencias.md` | Verificado |

## Discrepancias enunciado ↔ configuración de referencia
1. **ENU** permite Q-Learning o SARSA tabular, Dyna-Q o aproximación lineal; **PROP** restringe a Q-Learning tabular. → Compatible (subconjunto). Sin acción.
2. **ENU** muestra la tabla como `Q[nθ1][nθ2][nacciones]`, **sin el objetivo en el estado**. Con 4 objetivos se necesita una estrategia multiobjetivo → **D-01**.
3. **ENU** pide código para «Arduino IDE/ESP-IDF»; **PROP** propone PlatformIO. → Usar el framework Arduino y mantener la compilación en Arduino IDE (**D-08**).
4. **ENU** exige como mínimo 2 posiciones en la demo; **PROP** define 4. → Compatible; las 4 dan margen.
5. **ENU** exige un informe IEEE de máx. 6 páginas; **PROP** pide una estructura extensa. → La extensión manda; el detalle va al repositorio y a Pages.
