# Estado del proyecto

**Última actualización:** 2026-12-03 · **Etapa:** G4 (firmware) escrito y verificado en lógica; siguiente: compilar en la placa, calibrar (G1) y entrenar (G5) · **Días restantes:** 6 (sustentación el 2026-12-09)

## Hecho
- Enunciado oficial leído; requisitos consolidados (`requerimientos.md`) con 5 discrepancias registradas.
- 13 documentos del curso indexados por página (`00_referencias/indice_referencias.md`); el material queda solo en local.
- Verificación geométrica preliminar por cinemática directa (`04_modelado/scripts/verificar_alcanzabilidad.py`, 4 pruebas OK).
- Infraestructura: CLAUDE.md, 6 agentes, 12 skills, 9 reglas con alcance por ruta, 3 hooks probados, CI, plantillas de GitHub, esqueleto de Pages.
- Auditoría inicial: `auditorias/AUD-2026-12-01-inicial.md`.

- 2026-12-01: MDP formalizado (`04_modelado/MDP.md`); entorno simulado `05_simulacion/entorno.py` con 13 pruebas OK; corrección D-12 (LDR en la punta, LED en el botón).
- 2026-12-01: simulación Q-Learning (`07_validacion/resultados/resumen_simulacion.md`): llega a los 4 objetivos en 20–40 episodios; P2/P3 quedan 3–4 movimientos sobre el óptimo (compromiso velocidad–optimalidad documentado); 100 episodios/objetivo ≈ 2 h de robot a 0,3 s/mov.
- 2026-12-01: animaciones del aprendizaje (`07_validacion/graficas/animacion_P*.mp4/.gif`) y cuaderno de Colab con todo el proceso (`05_simulacion/Robot2GDL_QLearning_Proceso.ipynb`, generado por `construir_cuaderno.py`; copia en Drive › Agentes Inteligentes, que no se sincroniza sola).
- 2026-12-01: firmware ESP32 (`06_firmware/BrazoQLearning/`, Arduino IDE + PlatformIO) con guía explicada (`06_firmware/README.md`), electrónica (`03_electronica/README.md`), `config.h` generado de `robot_params.json`, registrador serial. Paridad C++↔Python verificada (26 pruebas). **Compila para ESP32** en GitHub Actions (PlatformIO); **no probado en la placa**. Corregido `firmware.yml`, que era inválido desde G0 y nunca había corrido.
- 2026-12-02: `03_electronica/README.md` reescrito como memoria técnica (11 secciones, 18 ecuaciones, 14 tablas, 7 figuras SVG generadas por `generar_figuras.py` con verificación de netlist y geometría). `calculos_electronica.py` ampliado (R* = √(R_on·R_off), ADC, LED, desacoplo, FP/FN), todo **teórico**. Arduino IDE marcado como **no verificado** en la guía del firmware. Inconsistencias abiertas: Anexo A del README (A1–A10).
- 2026-12-03: calibración de pulsos de los servos de la propietaria integrada (D-14): `robot_params.json`, `config.h`, `Robot::pulsoUs` lineal por tramos, memoria de electrónica (§4.2, Tablas 4 y 11, P-1) y `calculos_electronica.py` (C2). Pendiente: offsets/sentido (D-05) y compilar en la placa.
- 2026-12-09: sitio de GitHub Pages (`docs/`) reorganizado en pestañas (Teoría y proceso, Caracterización, Pruebas, Simulación, Código) con el montaje experimental vigente (`montaje_experimental`), la caracterización LED–LDR, el entrenamiento físico de P1/P2 (extraído de los registros seriales por `docs/construir_datos.py`), el Q-Learning sobre el mapa medido y un visor de código. El firmware de 8 acciones (`06_firmware/BrazoQLearningGlobal/`) y el de validación final (`06_firmware/BrazoQLearningFinal/`) se muestran en la pestaña Código.
- 2026-12-09: pestaña Teoría reescrita a partir del firmware `BrazoQLearningGlobal.ino`: requisitos, metodología, planos (eslabón 1 desde el STL, tablero desde el DXF; eslabón 2 nominal), esquema eléctrico (circuito del LED pendiente de confirmar), cinemática directa, arquitectura agente-entorno, MDP, ε-greedy, recompensa, criterio terminal, actualización TD, ciclo de entrenamiento y explicación por función con el código extraído del archivo real. P4 retirado del montaje experimental representado.
- 2026-12-09: pestaña Pruebas rediseñada en diez secciones (estrategia V&V, verificación del modelo, mapas LDR, hiperparámetros, entrenamiento físico, análisis por objetivo P1–P3, validación final, comparación, matriz de requisitos, conclusiones). `docs/construir_datos.py` reproduce las tablas Q a partir de las transiciones registradas: P2 = exportación r1 + registros 2 y 4 (sin CLEAR entre sesiones); P3 = solo registro 4 (confirma el CLEAR); diferencias ≤ 2·10⁻⁷. Métricas, cobertura (C_S, C_SA) y estados de requisitos calculados en `docs/js/fisico.js`. Pendiente: validación física con `BrazoQLearningFinal` y repetibilidad.
- 2026-12-09: el equipo informa que ensayó `BrazoQLearningFinal` en el robot, sin conservar el registro serial (`07_validacion/resultados/validacion_final/README.md`); el sitio lo declara como ensayo no verificable y mantiene el requisito como pendiente de validación. Autoría confirmada (B-05).

## Bloqueos (requieren a la propietaria)
- ~~B-01~~ **Resuelto 2026-12-01:** identidad local `Sarah Alejandra Cabeza Longo <scabeza@unicauca.edu.co>` (solo en este repo).
- ~~B-02~~ **Resuelto 2026-12-01:** repo `sarahaleja/BrazoRobticoPlanar`, **público** por decisión de la propietaria. `gh` sigue sin token: Issues/Projects/Milestones pendientes.
- **B-03 (parcial)** Recibidos el 2026-12-01: `Base.stl`, `Base_v2.stl`, `Eslabon_1.stl`, 3MF y G-code (ver `02_mecanica/inventario_cad.md`). DXF/SVG/PDF del tablero recibidos (consistentes con P1–P4 y con Base_v2). **Faltan:** eslabón 2, soporte del LED, botón con LDR, F3D, scripts de geometría, posiciones objetivo, MDP preliminar, línea de trabajo, componentes.
- **B-04** Material faltante: PDF de las unidades 2_2 y 2_4.
- ~~**B-05** Integrantes del equipo (autoría del informe).~~ Resuelto 2026-12-09: Sarah Alejandra Cabeza Longo y Laura Daniela Torres Artunduaga.
- ~~B-06~~ **Resuelto 2026-12-01:** ESP32 DevKit V1 y LED rojo (150 Ω, sin transistor).

## Decisiones pendientes
D-02 (tolerancia definitiva, tras PROT-03), D-05 (convención de q2: medir).

## Siguiente
1. Resolver B-03 (archivos de diseño) y B-04.
2. Auditar los archivos de diseño y cerrar G0.
3. G1 ∥ G2: ejecutar PROT-01..03 (servos, LDR) y decidir D-01..D-05. En electrónica: P-0..P-7 de `03_electronica/README.md` §10 (prioridad: P-3 espera de la LDR, P-4 R_on/R_off, P-5 umbral).
