# Matriz de trazabilidad

Requisito → referencia → decisión → modelo → implementación → prueba → resultado → evidencia. «—» indica que aún no existe. **Ningún requisito está cumplido** hasta que la columna de evidencia apunte a un artefacto verificable.

| REQ | Referencia | Decisión | Modelo | Implementación | Prueba | Resultado | Evidencia | Estado |
|---|---|---|---|---|---|---|---|---|
| REQ-ALG-01 Q-Learning ε-greedy | REF-U2_3-p6, REF-U1_1-p16 | D-01 | `04_modelado/MDP.md` | `05_simulacion/q_learning.py`; firmware (—) | `test_q_learning.py` (7 pruebas) | Aprende los 4 objetivos en simulación (SIMULADO) | `resumen_simulacion.md` | Parcial (falta firmware) |
| REQ-ALG-02 Sin cinemática inversa | REF-ENU-p1 | — | `cinematica.md` (—) | `verificar_alcanzabilidad.py` (solo FK) | `test_geometria.py` | 4 pruebas pasan (TEÓRICO) | CI `tests.yml` | En curso |
| REQ-ALG-03 Memoria | REF-ENU-p2 | D-01 | 4×1147×4 float = 71,7 KiB (TEÓRICO) | `06_firmware/BrazoQLearning/agente.h`, LittleFS | `pio run` (CI) + RAM libre en placa (—) | — | `03_electronica/calculos_electronica.py` | En curso |
| REQ-ALG-04 Agente en el ESP32 | REF-ENU-p2 | D-07 | — | `06_firmware/BrazoQLearning/BrazoQLearning.ino` | paridad C++↔Python (`test_paridad_firmware.py`); episodio real (—) | Paridad OK | — | En curso (falta placa) |
| REQ-MDP-01 MDP formal | REF-U1_2-p4..p22, REF-U1_4 | D-01..D-04 | `04_modelado/MDP.md` | `05_simulacion/entorno.py` | `test_entorno.py` (9 pruebas) | Retornos del camino más corto +97 a +106 vs fallo −750 (TEÓRICO) | `MDP.md` §6 | En curso (falta auditoría G2) |
| REQ-MDP-02 Pose inicial fija | REF-ENU-p1 | D-06 | Cálculo 01 | — | PROT-01 (—) | p_FK = (−50,0; 13,4) mm (TEÓRICO, D-05) | `alcanzabilidad_resultado.json` | Provisional |
| REQ-MDP-03 Objetivo reposicionable | REF-ENU-p1 | D-01 | — | serial (—) | — | — | — | Abierto |
| REQ-HW-01 Eslabones 8–12 cm | REF-ENU-p2 | D-11 | Cálculo 01 | `02_mecanica/stl/Eslabon_1.stl` (eslabón 2 no disponible) | `analizar_stl.py` + medición G1 (—) | Eslabón 1: 121,83 mm totales; L1 = 100 mm consistente, no medible desde el STL (TEÓRICO) | `inventario_cad.md` | Provisional |
| REQ-HW-03 LED-LDR | REF-ENU-p2 | D-02 | — | `target_sensor` (—) | PROT-03 (—) | — | — | Abierto |
| REQ-EVA-01 Curvas | Rúbrica 4 | — | Cálculo 22 | `07_validacion/analizar_sim.py` | — | Curvas SIMULADAS de recompensa acumulada (4 objetivos, 10 semillas) | `07_validacion/graficas/sim_base_2026-12-01_recompensa.png` | Parcial (faltan EXPERIMENTALES) |
| REQ-EVA-02 Demo ≥ 2 posiciones | REF-ENU-p4 | — | — | — | ensayo G6 (—) | — | — | Abierto |
| REQ-INF-01 IEEE ≤ 6 pp | REF-ENU-p4 | — | — | `08_informe/main.tex` (—) | `pdfinfo` (—) | — | — | Abierto |
| REQ-PROY-01 Objetivos P1–P4 | PROP | D-02, D-11 | Cálculo 06 | DXF del tablero (perforaciones Ø10,2 = P1–P4) + script | `test_objetivos_alcanzables_en_el_continuo` | Alcanzables en el continuo (d < 0,1 mm); en la malla de 5°: 0–3,5 mm (TEÓRICO) | `alcanzabilidad_resultado.json` | Verificado en diseño; falta medición física |
| REQ-PROY-02 Repo sin autoría de IA | PROP | D-09 | — | hooks + `settings.json` | prueba controlada de hooks | Bloqueo verificado | `.claude/hooks/` | En curso |
| REQ-PROY-03 Material no publicado | PROP | D-00 | — | `.gitignore` | `git check-ignore` | Ignorado | — | Verificado |
