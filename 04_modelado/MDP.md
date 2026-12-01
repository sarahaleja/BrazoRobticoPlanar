# Formulación del MDP: entorno, recompensa y terminación

**Estado:** propuesta aprobada por la propietaria el 2026-12-01 (D-01, D-03, D-04, D-07). Los valores numéricos son **iniciales** (`config/robot_params.json`, sección `entorno`). Se ajustan con la calibración (G1) y la simulación (G3).
**Implementación:** `05_simulacion/entorno.py`. **Pruebas:** `05_simulacion/tests/test_entorno.py` (13 pruebas, todas pasan). Todos los resultados de este documento son **TEÓRICOS** (cálculo sobre el modelo).

## 1. Problema
El agente debe llevar la punta del brazo desde la pose fija q₀ = (90°, 150°) hasta el objetivo P_k ∈ {P1, P2, P3, P4} con el menor número de movimientos. No conoce el modelo inverso (el enunciado prohíbe la cinemática inversa, REF-ENU-p1): aprende por interacción (REF-U1_1-p6) maximizando la recompensa acumulada (hipótesis de la recompensa, REF-U1_2-p11).

## 2. Estado
- s = (i₁, i₂), con q₁ = 5 i₁ ∈ [0°, 180°] y q₂ = 5 i₂ ∈ [0°, 150°]: N₁ = 37, N₂ = 31, |S| = **1147**.
- Índice plano s = i₁·N₂ + i₂, el mismo en Python y en el firmware.
- **Objetivo k:** el agente usa una tabla Q por objetivo (D-01). Formalmente, el estado completo es (s, k) con k constante en cada episodio. Las transiciones nunca cambian k, así que el MDP se separa en 4 MDP independientes y la tabla por objetivo es exactamente equivalente.
- **Propiedad de Markov** (REF-U1_2-p4): con k fijo, la siguiente pose y la recompensa dependen solo de (s, a). Se cumple en el modelo nominal. En el robot real, la holgura y la histéresis del servo hacen que la pose física dependa también del sentido del último movimiento: es una violación leve, que se cuantifica en G1 (R-03).
- **Posición de la punta (estimada, no medida):** cinemática directa con q₂ relativo al eslabón 1 (D-05):
  x = L₁ cos q₁ + L₂ cos(q₁+q₂),  y = L₁ sin q₁ + L₂ sin(q₁+q₂)  [mm], L₁ = L₂ = 100 mm.

## 3. Acciones
A = {0: q₁ + 5°, 1: q₁ − 5°, 2: q₂ + 5°, 3: q₂ − 5°}, |A| = 4.
- Se descarta «permanecer» (D-03): con costo por paso y terminación al llegar, no mejora nunca el retorno.
- Un paso mueve la punta entre **4,5 y 17,4 mm**, según la pose.

## 4. Transición
Determinista en el modelo nominal: s′ = s + Δ(a). Si s + Δ(a) sale del rango articular, **s′ = s** (el servo no se mueve) y se aplica la penalización de límite. En el robot, s′ es la pose ordenada (q_cmd); la pose alcanzada (q_fís) puede diferir, y esa diferencia se mide en G1.

## 5. Recompensa
R(s, a, s′) = r_paso + r_límite·[fuera de rango] + r_meta·[s′ es meta] + F(s, s′)

| Término | Valor inicial | Propósito |
|---|---|---|
| r_paso | −1 | Cada paso cuesta: el retorno máximo corresponde al camino más corto |
| r_límite | −5 | Acción inútil contra el tope del servo: además de perder un paso, se penaliza |
| r_meta | +100 | Llegar domina cualquier trayectoria fallida |
| F = γΦ(s′) − Φ(s), Φ(s) = −d(s, P_k)/10 mm, Φ(terminal) = 0 | 0,5–1,7 por paso típico | Orienta la exploración hacia el objetivo |

**Por qué esta forma de acercamiento:** F tiene forma de potencial (Ng, Harada y Russell, 1999; EXT). Por eso la política óptima del MDP con F es la misma que sin F: orienta la búsqueda sin cambiar cuál es el mejor camino. Se verificó numéricamente que, en cualquier trayectoria, Σ γᵗ Fₜ = γᵀ Φ(s_T) − Φ(s₀) (`test_aproximacion_es_de_potencial`).
La alternativa común r = d(s) − d(s′) **no** cumple esa forma con γ ≠ 1 y se descartó.
Con γ < 1, un intento contra el tope recibe F = (γ − 1)Φ(s) > 0, hasta +1 a 200 mm. Lo compensa r_límite = −5.

## 6. Terminación
- **Meta (terminal).** En simulación: d(s′, P_k) ≤ ε_d. En el robot: la LDR de la punta detecta el LED del botón (D-02, D-12).
- **Truncamiento:** 150 pasos. **No es terminal**: el algoritmo sigue haciendo bootstrap en el último estado.

Tolerancia inicial **ε_d = 5 mm**: el mínimo admisible es 3,5 mm, porque P1 y P3 quedan a 3,50 mm del estado de la malla más cercano. Con 3,5–5 mm cada objetivo tiene **un único estado meta**; con 10 mm, 4 a 7. El valor definitivo se fija con el cono de luz del LED sobre la LDR (PROT-03).

| Objetivo | Estado meta (q₁, q₂) | Error de malla | Pasos mínimos desde q₀ | Retorno del camino más corto (sin descuento / γ = 0,95) |
|---|---|---:|---:|---|
| P1 (−120, 120) | (105°, 60°) | 3,50 mm | 21 | +99,9 / +35,4 |
| P2 (0, 180) | (65°, 50°) | 1,26 mm | 25 | +104,1 / +32,1 |
| P3 (120, 120) | (15°, 60°) | 3,50 mm | 33 | +105,8 / +23,1 |
| P4 (0, 100) | (30°, 120°) | 0,00 mm | 18 | +97,0 / +39,8 |

Referencia de fallo: 150 pasos contra un tope dan −749,5 sin descuento y −99,9 con descuento. Llegar siempre se separa con claridad de no llegar.

## 7. Descuento y episodio
- Tarea **episódica** (REF-U1_2-p17).
- γ = 0,95 (REF-U1_2-p19) da un horizonte efectivo 1/(1 − γ) = 20 pasos, comparable a los 18–33 pasos mínimos. Así la meta pesa lo suficiente desde la pose inicial: γ³³ = 0,18 para P3, el objetivo más lejano.
- α = 0,3 y ε-greedy decreciente se ajustan en G3.

## 8. Diferencias entre simulación y robot (por cuantificar)
| Aspecto | Simulación | Robot |
|---|---|---|
| Pose | q_cmd exacta | q_fís con error del SG90 (banda muerta, holgura, carga) |
| Éxito | d ≤ ε_d por cinemática directa | Umbral de la LDR (luz ambiente, alineación, cono del LED) |
| Duración del paso | Instantánea | Movimiento + establecimiento + lectura del ADC |

## 9. Observaciones del espacio de trabajo
- En 286 de los 1147 estados la punta queda fuera del tablero (y < −50 mm, por delante del borde): está en el aire y no se considera colisión.
- Solo 1 estado pone la punta sobre la base. El riesgo de choque con la torre depende de la altura de la punta: se verifica en G1.

## Referencias
REF-ENU-p1, REF-U1_1-p6, REF-U1_2-p4/p11/p17/p19, REF-U2_3-p6 (`00_referencias/indice_referencias.md`).
EXT: A. Y. Ng, D. Harada y S. Russell, «Policy invariance under reward transformations: theory and application to reward shaping», ICML, 1999.
