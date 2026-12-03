# Registro de decisiones de diseño

Estados: **Aprobada** (por la propietaria) · **Propuesta** (recomendación técnica, pendiente de aprobación) · **Requiere decisión** (alternativas abiertas). Ninguna decisión matemática o física pasa a «Aprobada» sin confirmación explícita.

| ID | Tema | Estado | Fecha |
|---|---|---|---|
| D-00 | Material académico y hojas de datos fuera de git | Aprobada (instrucción de la propietaria) | 2026-12-01 |
| D-01 | Estrategia para 4 objetivos | Aprobada: una tabla Q por objetivo | 2026-12-01 |
| D-02 | Criterio de éxito y tolerancia de llegada | Parcial: robot = LDR; simulación ε_d = 5 mm provisional | 2026-12-01 |
| D-03 | Acción «permanecer» | Aprobada: eliminada (4 acciones) | 2026-12-01 |
| D-04 | Función de recompensa (shaping) | Aprobada: potencial γΦ(s′)−Φ(s); valores provisionales | 2026-12-01 |
| D-05 | Convención del ángulo del codo q2 y mapeo servo↔articulación | Requiere decisión (medición) | 2026-12-01 |
| D-06 | Posición inicial | Provisional (90°, 150°) | 2026-12-01 |
| D-07 | Entrenamiento: desde cero en hardware vs inicialización desde simulación | Aprobada: (iii) simulación para hiperparámetros, robot desde cero | 2026-12-01 |
| D-08 | Toolchain del firmware | Propuesta | 2026-12-01 |
| D-09 | Identidad Git y autoría | Aprobada | 2026-12-01 |
| D-10 | Visibilidad del repositorio | Aprobada: público | 2026-12-01 |
| D-11 | Versión de la base (v1 vs v2, eje desplazado 7 mm) | Aprobada: Base_v2 montada | 2026-12-01 |
| D-12 | Ubicación del sensor: LDR en la punta, LED en el botón | Aprobada (corrección de la propietaria) | 2026-12-01 |
| D-13 | Arquitectura del firmware: carpeta única Arduino IDE/PlatformIO, LittleFS, medición diferencial de la LDR | Propuesta | 2026-12-01 |

---

### D-01 Estrategia para los 4 objetivos
**Contexto:** el enunciado ilustra `Q[nθ1][nθ2][nacciones]` (REF-ENU-p2), y el objetivo es reposicionable.
- **A. Una tabla Q por objetivo:** 4 × 1147 × 5. En float32 son 22,9 kB por tabla y 91,8 kB en total; con int16 a escala fija, 45,9 kB. Respeta literalmente la forma del enunciado. Cada objetivo es un MDP estacionario independiente y el objetivo seleccionado elige la tabla.
- **B. Objetivo dentro del estado:** s = (q1, q2, k), con |S| = 4588 y la misma memoria.

**Análisis:** en el caso **tabular**, el objetivo k nunca cambia durante un episodio. Las transiciones no conectan bloques de k distintos, así que la tabla de B es diagonal por bloques y su aprendizaje es *idéntico* al de A: no hay generalización entre objetivos. La diferencia es solo de indexación y de presentación en el informe. B formaliza mejor la propiedad de Markov cuando la recompensa depende del objetivo (REF-U1_2-p4).
**Recomendación:** A en la implementación, descrita formalmente como B en el MDP (s = (q1, q2) | k). Una alternativa C, reentrenar una sola tabla en cada cambio de objetivo, se descarta por el tiempo que costaría en la demo.

### D-02 Criterio de éxito
**Hallazgo verificado** (`04_modelado/scripts/verificar_alcanzabilidad.py`, malla de 5°, convención D-05):

| Obj. | d_min a la malla (mm) | Estados ≤ 3,5 mm | Estados ≤ 10 mm | Desplazamiento por paso de 5° (mm) |
|---|---:|---:|---:|---|
| P1 | 3,50 | 1 | 4 | Δq1: 15,1 · Δq2: 8,7 |
| P2 | 1,26 | 1 | 7 | Δq1: 15,8 · Δq2: 8,7 |
| P3 | 3,50 | 1 | 4 | Δq1: 15,1 · Δq2: 8,7 |
| P4 | 0,00 | 1 | 7 | Δq1: 8,7 · Δq2: 8,7 |

**Implicaciones:**
1. Una tolerancia por cinemática directa menor de 3,5 mm deja **P1 y P3 inalcanzables** en el MDP discreto.
2. Con 5°, un paso mueve el efector entre 9 y 16 mm, más que el error que se tolera. La región de éxito es casi siempre **un único estado**.
3. El error físico del SG90 (banda muerta, holgura; por medir en G1) puede ser comparable al paso.

**Alternativas:**
- (a) Éxito por cinemática directa con tolerancia ε_d ∈ [3,5; 10] mm y confirmación por la LDR solo para evaluar.
- (b) Éxito solo por la LDR (el agente físico no conoce la cinemática directa como criterio).
- (c) Éxito = cinemática directa ∧ LDR.

**Recomendación preliminar:** en simulación, (a) con ε_d derivada del tamaño útil del cono de luz del LED del botón sobre la LDR de la punta medido en G1. En hardware, (c) para entrenar y (b) para el registro físico. Sin decisión hasta caracterizar el sistema óptico (PROT-03).

### D-03 Acción «permanecer»
Con penalización por paso y terminación al llegar, «permanecer» nunca mejora el retorno fuera de la meta. Solo agrega una acción (+25 % de tabla) y episodios más largos. Su única utilidad es una tarea **sin** terminación al llegar, donde hay que mantener la pose. Alternativas: eliminarla (4 acciones) o mantenerla y justificarla. Lo decide la propietaria junto con la condición terminal.

### D-04 Recompensa
Hay que distinguir: aproximación (shaping), penalización temporal, penalización por acción inválida (choque con un límite articular), recompensa terminal y confirmación física.
- La forma F = γΦ(s′) − Φ(s) con Φ = −d(s, P_k) **preserva la política óptima** (EXT: Ng et al., 1999).
- La forma frecuente r = d(s) − d(s′) **no** es exactamente de potencial cuando γ ≠ 1. La diferencia es (1 − γ)Φ(s′), y no se puede afirmar invariancia sin ese análisis.

Pendiente: revisar la recompensa del documento preliminar del MDP (archivo aún no disponible).

### D-05 Convención de q2
Supuesto actual: q2 relativo al eslabón 1, con q2 = 0 extendido. Con él, la pose inicial (90°, 150°) da p = (−50,0; 13,4) mm (codo casi plegado). Hay que verificar contra el montaje del servo del codo, en el CAD y físicamente, y medir el offset entre el comando del servo y el ángulo articular. Si la convención cambia, toda la tabla de D-02 se recalcula con el mismo script.

### D-06 Posición inicial
Referencia: (90°, 150°). Los documentos preliminares reportan otras posiciones; se auditarán cuando estén en el repositorio. Hay que verificar que la pose no colisiona con la base ni con el tablero y que es repetible (PROT-01).

### D-07 Entrenamiento físico
El enunciado pide que el agente aprenda «mediante la interacción directa con el entorno físico» (REF-ENU-p1). Copiar al ESP32 una tabla Q entrenada en simulación **podría interpretarse como incumplimiento**. Alternativas:
- (i) Entrenar desde cero en el hardware. Es lo más fiel al enunciado y lo más costoso en tiempo.
- (ii) Inicializar con Q simulada y afinar en hardware. Hay que declararlo y probablemente consultarlo con el docente.
- (iii) Simulación solo para elegir hiperparámetros, y entrenamiento real desde cero.

**Recomendación:** (iii). Requiere estimar el tiempo por paso en G1 y el número de episodios en G3.

### D-08 Toolchain
PlatformIO con `framework = arduino` y un sketch compatible con Arduino IDE (enunciado: «Arduino IDE/ESP-IDF»).

### D-09 Identidad Git
La identidad global del entorno es `Claude <noreply@anthropic.com>`, que está prohibida. Hay que configurar `git config --local` con la identidad que indique la propietaria y marcarla con `proyecto.autorizado`. **Aprobada:** `Sarah Alejandra Cabeza Longo <scabeza@unicauca.edu.co>` en `git config --local`, marcada en `proyecto.autorizado`.

### D-10 Visibilidad
La propietaria decidió mantener el repositorio **público**: Pages gratuito y útil como portafolio. Consecuencia: el material del profesor sigue excluido (D-00), y el flujo `seguridad.yml` verifica en cada push que no se versione ni se filtren credenciales.

### D-11 Versión de la base
`Base.stl` (v1, usada en el 3MF del 2026-11-25) y `Base_v2.stl` («salida cable lado eje») son idénticas salvo por un desplazamiento de **7 mm** de la torre y el servo respecto a los orificios M3 (ver `02_mecanica/inventario_cad.md`). Hay que definir cuál está o estará montada, porque fija la posición del eje del hombro (origen de P1–P4) sobre el tablero y debe coincidir con el DXF. Hasta decidirlo, las coordenadas de los objetivos siguen siendo provisionales.

**Evidencia nueva (DXF del tablero):** el tablero está diseñado para **Base_v2**: la silueta grabada y los orificios coinciden con ella. La Base v1 también encaja en los orificios, pero desplaza el eje del hombro ≈7 mm en +y y produce un error sistemático en todos los objetivos. **Recomendación:** montar Base_v2 (reimprimirla si la instalada es la v1) y medir la posición real del eje respecto al origen del tablero.

**Decisión (2026-12-01):** la propietaria confirma que la **Base_v2** está montada y que el robot está armado (servos, LED, LDR). Pendiente: medir la posición real del eje del hombro respecto al origen del tablero (PROT-01).

### D-12 Ubicación del sensor (corrección)
**Aprobada (2026-12-01, corrección de la propietaria):** la **LDR va en la punta del eslabón 2**, orientada hacia el tablero, y el **LED va dentro del botón objetivo**, iluminando hacia arriba. Reemplaza la configuración inicial (LED en la punta, LDR en el botón).
Implicaciones:
1. El botón necesita alimentación para el LED (cable al botón, controlado por un pin del ESP32); permite medir la LDR con el LED encendido y apagado y restar la luz ambiente.
2. El cable de la LDR recorre el brazo y cruza el codo (R-11).
3. La LDR en movimiento ve cambiar la luz ambiente con la pose: el umbral se calibra con el brazo en varias poses (PROT-03).
4. Criterio físico de llegada sin cambios: la lectura de la LDR supera el umbral.

### Aprobación 2026-12-01 (D-01, D-03, D-04, D-07; D-02 parcial)
La propietaria aprobó la propuesta: tabla Q por objetivo, 4 acciones, recompensa −1/paso + aproximación por potencial + premio de meta + penalización de límite, éxito en el robot por la LDR, y entrenamiento en el robot desde cero (la simulación solo elige hiperparámetros). Formalización: `04_modelado/MDP.md`. La tolerancia de simulación ε_d = 5 mm sigue provisional hasta caracterizar la LDR.

### D-13 Arquitectura del firmware (propuesta)
- **Carpeta única `06_firmware/BrazoQLearning/`** que abre Arduino IDE (exigido por el enunciado) y compila PlatformIO (`src_dir`). Sustituye la estructura `src/` + `include/` propuesta inicialmente.
- **Persistencia en LittleFS** y no en NVS: la partición NVS por defecto (~20 KiB) no alcanza para 71,7 KiB de tablas. Se guarda cada 10 episodios y al terminar `entrenar`.
- **Medición diferencial de la LDR** (LED apagado/encendido) porque la LDR se mueve con el brazo (D-12).
- **Lógica en C++ puro** (`entorno`, `agente`) para verificar la paridad con Python en el PC.
- Hardware confirmado por la propietaria (2026-12-01): **ESP32 DevKit V1** y **LED rojo** (150 Ω). Pines 18/19 (servos), 34 (LDR) y 25 (LED), aún por verificar en el montaje.

### D-14 Calibración de los servos (aprobada por la propietaria, 2026-12-03)
- **Evidencia:** sketch de la propietaria `07_validacion/datos_crudos/calibracion_servos/SERVOS1Y2JUNTAS.ino` (EXPERIMENTAL, sin incertidumbre ni repeticiones registradas).
- **Datos:** pulso para 0°/90°/180° del servo: hombro (GPIO18) 2500/1610/580 µs; codo (GPIO19) 2500/1580/570 µs. Ambos servos invertidos (0° → pulso mayor) y con el punto de 90° fuera del centro del recorrido.
- **Cambio:** `servo_pulso_min_us`/`servo_pulso_max_us` (500/2400 µs, nominales) se sustituyen por `servo_hombro_pulsos_us` y `servo_codo_pulsos_us`. El firmware pasa de `map` lineal de dos puntos a interpolación lineal por tramos de tres puntos con redondeo (`Robot::pulsoUs`), la misma fórmula del sketch; `attach` usa los extremos calibrados.
- **No resuelto por esta calibración (requiere decisión tras medir):** la relación entre el ángulo del servo y q1/q2 del modelo (`offset_hombro_deg`, `offset_codo_deg`, `invertir_codo`; D-05). El firmware no tiene inversión para el hombro: si con el servo en 0–180° el eslabón 1 gira en sentido horario, hay que decidir cómo corregirlo.
