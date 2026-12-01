# Índice de referencias académicas

**Fuente:** carpeta Drive de Diseño de Agentes Inteligentes 2026-2 (docente C. Sánchez). Los PDF se guardan **solo en local** en `00_referencias/material_asignatura/` (excluido de git, D-00). Las páginas son las del PDF (verificadas con `pdftotext -f N -l N`). Las ecuaciones se transcriben tal como aparecen; si la extracción de texto no basta, la columna dice «verificar visualmente».

Fecha de indexación: 2026-12-01. Método: extracción por página y búsqueda de términos (`indexar-referencias`).

## Documentos disponibles

| Doc | Archivo local | Pág. | Unidad / contenido |
|---|---|---:|---|
| ENU | `Enunciado_Idea1_Robot2GDL.pdf` | 4 | Enunciado oficial del proyecto, rúbrica, lineamientos de sustentación |
| U0 | `U0_Presentacion.pdf` | 9 | Presentación de la asignatura, objetivos, evaluación (proyectos 30 %) |
| U1_1 | `U1_1.pdf` | 34 | U1: RL vs paradigmas, bandits, exploración/explotación, ε-greedy, UCB |
| U1_2 | `U1_2.pdf` | 29 | U1: MDP, propiedad de Markov, función dinámica, hipótesis de recompensa, retorno, descuento |
| U1_3 | `U1_3.pdf` | 10 | U1: MDP en Gymnasium (FrozenLake, step/reset, retorno) |
| U1_4 | `U1_4.pdf` | 30 | U1: políticas, funciones de valor, ecuaciones de Bellman, optimalidad |
| U1_5 | `U1_5.pdf` | 31 | U1: programación dinámica (evaluación, mejora, iteración de política y de valor, GPI) |
| U2_1 | `U2_1.pdf` | 41 | U2: Monte Carlo (predicción, control, ES, ε-soft, off-policy, muestreo de importancia) |
| U2_3 | `U2_3.pdf` | 14 | U2: **Q-Learning**, comparación con SARSA, off-policy |
| U2_5 | `U2_5.pdf` | 37 | U2: modelos, planificación, Dyna-Q, Dyna-Q+ (no autorizado en el proyecto) |
| U3_1–U3_4 | `U3_*.pdf` | 39/34/23/31 | U3: aproximación de funciones (no autorizada en el proyecto; solo contexto) |

**Faltantes:** U2_2 (con alta probabilidad, TD(0) y SARSA: tareas 9–10) y U2_4. Son necesarias para citar la formulación de TD que antecede a Q-Learning → **pedir a la propietaria**.

## Conceptos → páginas

| ID | Doc | Pág. | Concepto | Ecuación / contenido (transcrito) | Aplicación en el proyecto |
|---|---|---:|---|---|---|
| REF-U1_1-p6 | U1_1 | 6 | Ciclo agente–entorno | Diagrama AGENTE ↔ ENTORNO (verificar visualmente) | Arquitectura: ESP32 = agente; brazo + tablero + LDR = entorno |
| REF-U1_1-p8 | U1_1 | 8 | Exploración vs explotación | — | Justifica ε-greedy |
| REF-U1_1-p11 | U1_1 | 11–12 | Valor de acción | q*(a); Q(a) como promedio de recompensas | Base de la estimación Q |
| REF-U1_1-p16 | U1_1 | 16 | ε-greedy | «Probabilidad 1−ε: selecciona la opción con mayor Q_t(a) (greedy); probabilidad ε: acción totalmente al azar» | Cálculo 20, firmware `select_action` |
| REF-U1_1-p19 | U1_1 | 19 | Actualización incremental, tasa de aprendizaje | Título «Actualización Q(a) (Python) — Tasa de aprendizaje»; código en imagen: verificar visualmente | Interpretación de α |
| REF-U1_2-p4 | U1_2 | 4 | Propiedad de Markov | «Necesitamos un Estado (S_t) que contenga TODA la información relevante del pasado… El futuro es independiente del pasado, dado el presente» | Auditoría del estado (q1, q2) ± objetivo |
| REF-U1_2-p5 | U1_2 | 5 | Ciclo agente–entorno (MDP) | S_t, A_t, R_{t+1} | Cálculo 14 |
| REF-U1_2-p7 | U1_2 | 7 | Función dinámica | «Efecto: probabilidad de terminar en el estado S′ y recibir una recompensa r»; ej.: p(S1′,−1\|S,a2)=0.7 | Cálculo 11 (transición determinista nominal) |
| REF-U1_2-p11 | U1_2 | 11–14 | Hipótesis de la recompensa | Objetivo: maximizar la recompensa acumulada esperada | Cálculo 12 |
| REF-U1_2-p17 | U1_2 | 17–18 | Tareas episódicas/continuas | G_t = R_{t+1} + R_{t+2} + … + R_T | Cálculo 13: tarea episódica |
| REF-U1_2-p19 | U1_2 | 19–20 | Factor de descuento | G_t = R_{t+1} + γR_{t+2} + γ²R_{t+3} + … | Cálculo 15, elección de γ |
| REF-U1_2-p22 | U1_2 | 22–23 | Retorno descontado episódico | G_t = R_{t+1} + γG_{t+1} | Curvas de retorno |
| REF-U1_4-p4 | U1_4 | 4–6 | Política determinista/estocástica | π(a\|s) | Cálculo 20 |
| REF-U1_4-p8 | U1_4 | 8–9 | Función de valor de estado | Texto: «qué recompensa puedo obtener desde S_t=s si sigo π»; G_t = R_{t+1}+γR_{t+2}+γ²R_{t+3}+… (ecuación de v_π en imagen: verificar visualmente) | Cálculo 16 |
| REF-U1_4-p11 | U1_4 | 10–11 | Bellman para v_π | Ecuación en imagen: verificar visualmente. Forma estándar de referencia: EXT-SB18 ec. 3.14 | Cálculo 17 |
| REF-U1_4-p16 | U1_4 | 16–17 | Bellman para q_π | Ecuación en imagen: verificar visualmente (EXT-SB18 §3.5) | Cálculo 17 |
| REF-U1_4-p19 | U1_4 | 18–21 | Políticas óptimas | π* ≥ π ∀s | Cálculo 22 |
| REF-U1_4-p22 | U1_4 | 22–24 | Optimalidad de Bellman | Título «Ecuación de optimidad para v*»; ecuación en imagen: verificar visualmente (EXT-SB18 ec. 3.20) | Fundamento del objetivo de Q-Learning |
| REF-U1_5-p24 | U1_5 | 24 | GPI | Evaluación ↔ mejora | Contexto teórico de convergencia |
| REF-U2_1-p27 | U2_1 | 27–29 | Políticas ε-soft / ε-greedy | ε-greedy como política ε-soft | Garantía de exploración |
| REF-U2_1-p32 | U2_1 | 32–35 | Off-policy: política objetivo vs comportamiento | π(a\|s) objetivo, b(a\|s) comportamiento | Interpretar Q-Learning como off-policy |
| REF-U2_3-p6 | U2_3 | 6 | **Regla de Q-Learning** | Q(S_t,A_t) ← Q(S_t,A_t) + α[R_{t+1} + γ max_{a′} Q(S_{t+1},a′) − Q(S_t,A_t)]; «aprende directamente Q* sin iterar entre evaluación y mejora» | Cálculo 19; núcleo de `q_learning.py` y `q_learning.cpp` |
| REF-U2_3-p7 | U2_3 | 7 | Algoritmo Q-Learning | Pseudocódigo (verificar visualmente) | Estructura del bucle de episodio |
| REF-U2_3-p8 | U2_3 | 8–9 | SARSA vs Q-Learning | Q-Learning encuentra la ruta óptima; SARSA aprende más seguro | Discusión |
| REF-U2_3-p10 | U2_3 | 10–11 | Off-policy sin muestreo de importancia | Objetivo con max_{a′} | Discusión |
| REF-ENU-p1 | ENU | 1 | Objetivo y restricción | Prohíbe la cinemática inversa; solo cinemática directa | REQ-ALG-02 |
| REF-ENU-p2 | ENU | 2–3 | Hardware y rutas algorítmicas | Q[nθ1][nθ2][nacciones] en SRAM, ε-greedy | REQ-HW-*, D-01 |
| REF-ENU-p3 | ENU | 3–4 | Rúbrica y sustentación | 15/15/35/15/20; ≥2 posiciones; IEEE ≤ 6 pp | REQ-EVA-*, REQ-INF-* |

## Vacíos y bibliografía externa
- **TD(0)** (Cálculo 18): no está en el material disponible → pendiente de U2_2. Si no aparece, usar **EXT-SB18**: Sutton & Barto, *Reinforcement Learning: An Introduction*, 2.ª ed., 2018, cap. 6 (TD), §6.5 (Q-Learning).
- **Cinemática de robots planares:** el material de la asignatura no la cubre → EXT a definir (texto de robótica que indique la propietaria).
- **Shaping basado en potencial:** no está en el material → EXT: Ng, Harada & Russell, «Policy invariance under reward transformations», ICML 1999.
- **Hojas de datos:** SG90, ESP32 (Espressif), GL5528 → `03_electronica/componentes.md` con URL; los PDF no se versionan.
