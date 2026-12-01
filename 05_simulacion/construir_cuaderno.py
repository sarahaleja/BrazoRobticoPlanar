"""Construye el cuaderno de Colab del proyecto con el formato de las tareas del curso.

El código de las celdas del entorno y del agente se copia TEXTUALMENTE de entorno.py y
q_learning.py, y los parámetros de config/robot_params.json: el cuaderno muestra exactamente
el código versionado, sin una segunda versión que pueda diferir. El cuaderno es autocontenido
(no necesita clonar el repositorio para ejecutarse).

Uso: python3 05_simulacion/construir_cuaderno.py
Salida: 05_simulacion/Robot2GDL_QLearning_Proceso.ipynb (sin ejecutar)
"""
import json
import pprint
from pathlib import Path

import nbformat as nbf

RAIZ = Path(__file__).resolve().parents[1]
RAW = "https://raw.githubusercontent.com/sarahaleja/BrazoRobticoPlanar/main"
REPO = "https://github.com/sarahaleja/BrazoRobticoPlanar"
COLAB = "https://colab.research.google.com/github/sarahaleja/BrazoRobticoPlanar/blob/main/05_simulacion/Robot2GDL_QLearning_Proceso.ipynb"

ENTORNO = (RAIZ / "05_simulacion" / "entorno.py").read_text(encoding="utf-8")
AGENTE = (RAIZ / "05_simulacion" / "q_learning.py").read_text(encoding="utf-8")
PARAMS = json.loads((RAIZ / "config" / "robot_params.json").read_text(encoding="utf-8"))
CFG = json.loads((RAIZ / "05_simulacion" / "config" / "base.json").read_text(encoding="utf-8"))

md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
C = []

# ---------------------------------------------------------------- portada
C.append(md(f"""# **Proyecto Final: Agente Q-Learning para un Brazo Robótico Planar de 2 GDL**

**Diseño de Agentes Inteligentes 2026-2 · Departamento de Física · Universidad del Cauca**

**Estudiante:** Sarah Alejandra Cabeza Longo · **Entrega y sustentación:** 9 de diciembre de 2026

[![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)]({COLAB}) · Repositorio: {REPO}

---

## Objetivos de Aprendizaje
* Formular la tarea de alcance (*reaching task*) del brazo como un **Proceso de Decisión de Markov (MDP)**.
* Diseñar el **entorno**, las **recompensas** y las **penalizaciones** que guían al agente hacia el objetivo.
* Implementar el algoritmo de control por diferencias temporales **off-policy: Q-Learning tabular** con política **ε-greedy**.
* Entrenar al agente en simulación para los **cuatro objetivos** del tablero y analizar las curvas de **recompensa acumulada vs. episodios**.
* Visualizar cómo cambia el comportamiento del brazo a medida que aprende.

---"""))

C.append(md("""## Descripción del Problema

Un brazo robótico planar de dos eslabones, movido por dos servomotores SG90 y controlado por un **ESP32**, debe aprender por sí mismo a llevar su punta desde una **posición inicial fija** hasta un **objetivo** sobre el tablero. El docente puede cambiar el objetivo durante la sustentación.

* **Brazo:** eslabones de $L_1 = L_2 = 100$ mm impresos en PLA. Hombro $q_1 \\in [0°, 180°]$, codo $q_2 \\in [0°, 150°]$.
* **Inicio ($S_0$):** $q = (90°, 150°)$, con el brazo plegado.
* **Tablero:** $320 \\times 270$ mm, con el origen $(0, 0)$ en el eje del hombro.
* **Objetivos:**

| Objetivo | $x$ [mm] | $y$ [mm] |
| :---: | :---: | :---: |
| **P1** | −120 | 120 |
| **P2** | 0 | 180 |
| **P3** | 120 | 120 |
| **P4** | 0 | 100 |

* **Detección de llegada:** una **fotorresistencia (LDR) en la punta del eslabón 2** detecta la luz de un **LED montado en el botón objetivo**.

> ⚠️ **Restricción algorítmica del enunciado:** solo se permiten métodos vistos en la asignatura y **no se permite la cinemática inversa**. La cinemática directa solo se usa para **estimar** la posición actual de la punta.

> 📌 Todos los resultados de este cuaderno son **SIMULADOS**. Los experimentales se obtienen al entrenar el agente en el robot real."""))

# ---------------------------------------------------------------- 1
C.append(md("""# 1. CONFIGURACIÓN Y PARÁMETROS

Primero se importan las librerías y se cargan los parámetros del problema. En el proyecto todos los números viven en un único archivo, `config/robot_params.json`, y cada uno indica su **estado**: *verificado en diseño* (comprobado contra el CAD o el DXF), *provisional* (valor inicial que se ajustará) o *aprobado*. Así la simulación y el firmware del ESP32 usan exactamente los mismos valores."""))
C.append(code("""import json, time
import numpy as np                    # cálculo numérico (tabla Q, cinemática)
import pandas as pd                   # tablas de resultados
import matplotlib.pyplot as plt       # gráficas
from matplotlib.animation import FuncAnimation
from IPython.display import display, HTML

plt.rcParams.update({'figure.dpi': 110, 'axes.spines.top': False, 'axes.spines.right': False})
AZUL, AZUL_CLARO, NARANJA, GRIS = '#257de0', '#b6d5f8', '#f47230', '#666666'"""))
C.append(code("# Contenido de config/robot_params.json (fuente única de parámetros del proyecto)\nPARAMETROS = " +
              pprint.pformat(PARAMS, width=110, sort_dicts=False) + "\n\n" +
              """# Resumen de los parámetros principales y su estado de verificación
g, a, e = PARAMETROS['geometria'], PARAMETROS['articulaciones'], PARAMETROS['entorno']
resumen = [('Eslabón 1, L1 [mm]', g['L1_mm']), ('Eslabón 2, L2 [mm]', g['L2_mm']),
           ('Rango del hombro q1 [°]', a['q1_rango_deg']), ('Rango del codo q2 [°]', a['q2_rango_deg']),
           ('Posición inicial [°]', a['q_inicial_deg']), ('Tolerancia de llegada [mm]', e['tolerancia_exito_mm'])]
display(pd.DataFrame([(n, d['valor'], d['estado']) for n, d in resumen], columns=['Parámetro', 'Valor', 'Estado']))"""))

# ---------------------------------------------------------------- 2
C.append(md("""# 2. CINEMÁTICA DIRECTA Y ESPACIO DE TRABAJO

## 2.1 ¿Dónde está la punta?
El agente decide en términos de **ángulos**, pero el objetivo está en **milímetros** sobre el tablero. La **cinemática directa** traduce ángulos a posición: dado $(q_1, q_2)$, calcula $(x, y)$ de la punta. Con $q_2$ medido respecto al eslabón 1:

$$x = L_1\\cos q_1 + L_2\\cos(q_1+q_2), \\qquad y = L_1\\sin q_1 + L_2\\sin(q_1+q_2) \\quad [\\mathrm{mm}]$$

Es la única relación geométrica que usa el agente. El camino contrario, calcular los ángulos a partir del punto deseado (cinemática inversa), está prohibido: el agente tiene que **descubrir** qué ángulos llevan al objetivo.

## 2.2 Discretización
Q-Learning tabular necesita un número finito de estados. Cada articulación se mueve en pasos de **5°**:
* $q_1$: 0°, 5°, …, 180° → **37 valores**
* $q_2$: 0°, 5°, …, 150° → **31 valores**
* Total: $37 \\times 31 =$ **1147 estados**

La celda siguiente dibuja la posición de la punta para los 1147 estados (barrido de cinemática directa, usado solo como **análisis**), la pose inicial y los cuatro objetivos."""))
C.append(code("""L1, L2 = PARAMETROS['geometria']['L1_mm']['valor'], PARAMETROS['geometria']['L2_mm']['valor']

def cinematica_directa(q1_deg, q2_deg):
    \"\"\"Posición (x, y) de la punta y del codo en mm, a partir de los ángulos en grados.\"\"\"
    q1, q2 = np.deg2rad(q1_deg), np.deg2rad(q2_deg)
    codo = (L1 * np.cos(q1), L1 * np.sin(q1))
    punta = (codo[0] + L2 * np.cos(q1 + q2), codo[1] + L2 * np.sin(q1 + q2))
    return codo, punta

# Malla de ángulos (pasos de 5°) y posición de la punta en cada estado
q1s, q2s = np.arange(0, 181, 5), np.arange(0, 151, 5)
Q1, Q2 = np.meshgrid(q1s, q2s, indexing='ij')
_, (X, Y) = cinematica_directa(Q1, Q2)
objetivos = {k: v for k, v in PARAMETROS['objetivos_mm'].items() if k.startswith('P')}

fig, ax = plt.subplots(figsize=(7.5, 6))
ax.add_patch(plt.Rectangle((-160, -50), 320, 270, fill=False, ec='#b3b3b3', label='tablero 320 × 270 mm'))
ax.scatter(X, Y, s=3, color='#9dc8f7', label='punta en cada uno de los 1147 estados')
codo, punta = cinematica_directa(90, 150)
ax.plot([0, codo[0], punta[0]], [0, codo[1], punta[1]], '-o', color=AZUL, lw=4, mfc='white', label='pose inicial (90°, 150°)')
for k, (tx, ty) in objetivos.items():
    ax.add_patch(plt.Circle((tx, ty), 8.1, fill=False, ec=NARANJA, lw=1.5))
    ax.text(tx, ty + 12, k, ha='center', fontweight='bold')
ax.set_aspect('equal'); ax.set_xlabel('x [mm]'); ax.set_ylabel('y [mm]')
ax.set_title('Espacio de trabajo discretizado (TEÓRICO)', loc='left'); ax.legend(loc='lower right', fontsize=8)
plt.show()

# ¿Qué tan cerca de cada objetivo queda el estado más cercano de la malla?
filas = []
for k, (tx, ty) in objetivos.items():
    d = np.hypot(X - tx, Y - ty); i = np.unravel_index(d.argmin(), d.shape)
    filas.append({'Objetivo': k, 'Estado más cercano (q1, q2) [°]': (q1s[i[0]], q2s[i[1]]),
                  'Distancia [mm]': round(d.min(), 2), 'Estados a ≤ 5 mm': int((d <= 5).sum())})
display(pd.DataFrame(filas))"""))
C.append(md("""**Interpretación:**
* Los cuatro objetivos están **dentro del alcance** del brazo (radio máximo de 200 mm).
* Por la malla de 5°, la punta no pasa exactamente por P1 ni por P3: el estado más cercano queda a **3,5 mm**. Por eso la tolerancia de llegada en simulación debe ser de al menos 3,5 mm; se usa **5 mm**.
* Con 5 mm, cada objetivo tiene **un solo estado de llegada**. El agente debe encontrar esa combinación exacta de ángulos.
* Un paso de 5° mueve la punta entre 4,5 y 17,4 mm, según la pose."""))

# ---------------------------------------------------------------- 3
C.append(md("""# 3. EL ENTORNO COMO UN MDP

Un MDP (Unidad 1_2) se define por sus **estados**, **acciones**, **transiciones**, **recompensas** y **factor de descuento**. En este proyecto:

| Componente | Definición |
| :--- | :--- |
| **Estado $S$** | Par de índices $(i_1, i_2)$, con $q_1 = 5 i_1$ y $q_2 = 5 i_2$. En la tabla Q se usa el número de fila $s = 31\\,i_1 + i_2$ |
| **Acciones $A$** | `0`: hombro +5° · `1`: hombro −5° · `2`: codo +5° · `3`: codo −5° |
| **Transición** | Determinista: la articulación se mueve 5°. Si el movimiento saldría del rango del servo, **el brazo no se mueve** |
| **Objetivo** | Una **tabla Q por objetivo**. Formalmente el objetivo es parte del estado, pero no cambia durante el episodio |
| **Descuento $\\gamma$** | 0,95 |

**Propiedad de Markov** (Unidad 1_2, p. 4): *el futuro es independiente del pasado, dado el presente*. Aquí la siguiente pose depende solo de la pose actual y de la acción, sin importar cómo se llegó a ella.

## 3.1 Implementación del entorno
La clase `EntornoBrazo` es el **mundo** en el que aprende el agente. Sus métodos principales:

| Método | Qué hace |
| :--- | :--- |
| `reset(objetivo)` | Inicia un episodio: brazo en (90°, 150°) y objetivo elegido |
| `step(accion)` | Mueve una articulación y devuelve la nueva pose, la recompensa y si el episodio terminó |
| `cinematica_directa(s)` | Posición estimada de la punta en mm |
| `es_meta(s)` | ¿La punta quedó a ≤ 5 mm del objetivo? |
| `potencial(s)` | Valor del término de acercamiento (sección 4) |

El código de la celda es **textualmente** el archivo `05_simulacion/entorno.py` del repositorio."""))
C.append(code("# ===== 05_simulacion/entorno.py (copiado del repositorio) =====\n" + ENTORNO))
C.append(md("## 3.2 Prueba del entorno\nAlgunos movimientos a mano hacia P2, para ver cómo responde. El último intenta subir el codo por encima de 150°: el brazo no se mueve y aparece la penalización `limite`."))
C.append(code("""params = Parametros.desde_dict(PARAMETROS)
env = EntornoBrazo(params)
print(f'Estados: {env.n_estados}  |  Acciones: {env.n_acciones}  |  Estado inicial: {env.s0} -> q = {env.angulos(env.s0)}')

env.reset('P2')
for accion, nombre in [(0, 'hombro +5°'), (3, 'codo -5°'), (3, 'codo -5°'), (2, 'codo +5°'), (2, 'codo +5° (tope)')]:
    r = env.step(accion)
    print(f'{nombre:16s} -> q = {env.angulos(r.estado)}  distancia = {r.distancia_mm:6.1f} mm  '
          f'recompensa = {r.recompensa:+.2f}  ', {k: round(v, 2) for k, v in r.componentes.items()})"""))

# ---------------------------------------------------------------- 4
C.append(md("""# 4. RECOMPENSAS Y PENALIZACIONES

La recompensa le dice al agente **qué es bueno**, pero no **cómo** lograrlo (hipótesis de la recompensa, Unidad 1_2). Cada movimiento recibe:

$$R = r_{\\text{paso}} + r_{\\text{límite}} + r_{\\text{meta}} + F(s, s')$$

| Qué pasa | Puntos | Para qué sirve |
| :--- | :---: | :--- |
| Cada movimiento ($r_{\\text{paso}}$) | −1 | Premia llegar con pocos movimientos |
| Intentar pasar el tope del servo ($r_{\\text{límite}}$) | −5 | Evita gastar movimientos contra los límites |
| Llegar al objetivo ($r_{\\text{meta}}$) | +100 | Llegar pesa más que cualquier intento fallido |
| Acercarse o alejarse ($F$) | ±0,5 a 1,7 por movimiento | Orienta la búsqueda hacia el objetivo |

## 4.1 El término de acercamiento
$$F(s, s') = \\gamma\\,\\Phi(s') - \\Phi(s), \\qquad \\Phi(s) = -\\frac{d(s)}{10\\ \\mathrm{mm}}, \\qquad \\Phi(\\text{terminal}) = 0$$

donde $d(s)$ es la distancia de la punta al objetivo. Si un movimiento acerca la punta, $F > 0$; si la aleja, $F < 0$.

Esta forma, llamada **basada en potencial** (Ng, Harada y Russell, 1999), tiene una propiedad clave: **no cambia cuál es el mejor camino**. A lo largo de cualquier episodio, la suma descontada de $F$ depende solo del estado inicial y del final ($\\sum_t \\gamma^t F_t = \\gamma^T \\Phi(s_T) - \\Phi(s_0)$), no del camino recorrido. En los episodios que llegan, $\\Phi(s_T) = 0$, así que todos los caminos reciben el mismo aporte total: el término acelera el aprendizaje sin engañar al agente sobre qué camino conviene.

## 4.2 Fin del episodio
* **Terminal (llegó):** la punta queda a ≤ 5 mm del objetivo. En el robot, la LDR detecta el LED.
* **Truncamiento:** se agotan 150 movimientos. **No es un estado terminal**: el agente no llegó, pero el estado siguiente sí tiene futuro, así que en la actualización se sigue usando su valor (*bootstrap*).

## 4.3 Comprobación numérica
La celda calcula los puntos que obtendría un agente perfecto (el camino más corto) frente a un agente que nunca llega."""))
C.append(code("""filas = []
for k in params.objetivos:
    # Estado de llegada de cada objetivo (barrido de cinemática directa, solo para análisis)
    meta = [(i1, i2) for i1 in range(env.N1) for i2 in range(env.N2) if env.es_meta((i1, i2), k)][0]
    # Camino más corto: mover cada articulación directamente hacia su valor de llegada
    acciones = ([0 if meta[0] > env.s0[0] else 1] * abs(meta[0] - env.s0[0]) +
                [2 if meta[1] > env.s0[1] else 3] * abs(meta[1] - env.s0[1]))
    env.reset(k)
    G = sum(env.step(a).recompensa for a in acciones)
    filas.append({'Objetivo': k, 'Punto de llegada (q1, q2) [°]': env.angulos(meta),
                  'Movimientos mínimos': len(acciones), 'Puntos del camino más corto': round(G, 1)})
display(pd.DataFrame(filas))

env.reset('P3')
G_fallo = sum(env.step(2).recompensa for _ in range(params.max_pasos))   # 150 movimientos contra el tope
print(f'Agente que nunca llega (150 movimientos contra el tope): {G_fallo:.1f} puntos')

# Verificación de la propiedad de potencial en una trayectoria al azar
rng = np.random.default_rng(0); env.reset('P2'); phi0, suma, g_t = env.potencial(env.s0), 0.0, 1.0
for _ in range(60):
    r = env.step(int(rng.integers(4))); suma += g_t * r.componentes['aproximacion']; g_t *= params.gamma
    if r.terminado or r.truncado: break
print(f'Suma descontada de F = {suma:.6f}   |   γ^T Φ(s_T) − Φ(s_0) = {g_t * env.potencial(r.estado, r.terminado) - phi0:.6f}')"""))
C.append(md("""**Interpretación:**
* El camino más corto da entre **+97 y +106 puntos**; un agente que nunca llega obtiene **−749,5**. La diferencia es enorme, así que el agente tiene un incentivo claro para aprender a llegar.
* Las dos últimas cifras coinciden: la suma del término de acercamiento depende solo del inicio y del final, como predice la teoría del potencial."""))

# ---------------------------------------------------------------- 5
C.append(md("""# 5. EL AGENTE: Q-LEARNING TABULAR

## 5.1 La tabla Q
El agente guarda una **tabla Q** de 1147 filas (estados) × 4 columnas (acciones). Cada casilla $Q(s, a)$ estima **cuántos puntos obtendrá** si en el estado $s$ hace la acción $a$ y después actúa de la mejor forma. Al principio vale 0: el agente no sabe nada.

## 5.2 Regla de actualización (Unidad 2_3, p. 6)
Después de cada movimiento $(S_t, A_t) \\rightarrow (R_{t+1}, S_{t+1})$:

$$Q(S_t,A_t)\\leftarrow Q(S_t,A_t)+\\alpha\\Big[\\underbrace{R_{t+1}+\\gamma\\max_{a'}Q(S_{t+1},a')}_{\\text{objetivo TD}}-Q(S_t,A_t)\\Big]$$

* **Objetivo TD:** lo que se ganó ahora más lo mejor que se puede ganar desde el estado siguiente, descontado por $\\gamma$.
* **Error TD:** la diferencia entre el objetivo y la estimación actual. La estimación se mueve una fracción $\\alpha = 0{,}3$ hacia el objetivo.
* Es **off-policy** (Unidad 2_3, p. 10): aprende el valor de la **mejor** acción ($\\max_{a'}$), aunque el agente explore con otra.

## 5.3 Exploración vs. explotación: ε-greedy (Unidad 1_1, p. 16)
* Con probabilidad $\\varepsilon$: acción **al azar** (explorar).
* Con probabilidad $1-\\varepsilon$: la acción con mayor $Q$ (explotar). Si hay empate, una de ellas al azar.

$\\varepsilon$ empieza en 1 (todo al azar) y decae con los episodios: $\\varepsilon_k = \\max(0{,}05,\\ 0{,}98^k)$.

## 5.4 Implementación del agente
| Función | Qué hace |
| :--- | :--- |
| `AgenteQ.elegir_accion` | Política ε-greedy |
| `AgenteQ.actualizar` | Regla de Q-Learning |
| `epsilon_episodio` | Decaimiento de ε |
| `entrenar_episodio` | Un episodio completo: elegir → mover → aprender, hasta llegar o agotar los movimientos |
| `evaluar_politica` | Recorrido **sin exploración** para medir lo aprendido |

El código es **textualmente** el archivo `05_simulacion/q_learning.py`."""))
C.append(code("# ===== 05_simulacion/q_learning.py (copiado del repositorio) =====\n" + AGENTE))
C.append(md("## 5.5 Prueba de la regla de actualización\nUn caso calculado a mano: si $Q(s{=}0, a{=}1) = 0$, la recompensa es 1 y el mejor valor del estado siguiente es 4, con $\\alpha = 0{,}5$ y $\\gamma = 0{,}9$:\n$$Q \\leftarrow 0 + 0{,}5\\,[\\,1 + 0{,}9 \\cdot 4 - 0\\,] = 2{,}3$$"))
C.append(code("""prueba = AgenteQ(n_estados=3, n_acciones=2, alpha=0.5, gamma=0.9, rng=np.random.default_rng(0))
prueba.Q[1] = [2.0, 4.0]                      # valores del estado siguiente
prueba.actualizar(s=0, a=1, r=1.0, s_sig=1, terminal=False)
print('Q(0, 1) =', prueba.Q[0, 1], '(esperado 2.3)')"""))

# ---------------------------------------------------------------- 6
C.append(md("""# 6. ENTRENAMIENTO DE UN OBJETIVO (P2)

## 6.1 Bucle de entrenamiento
```
Inicializar Q(s, a) = 0
Para cada episodio k = 1, 2, …, 400:
    ε ← max(0,05; 0,98^k)
    S ← pose inicial (90°, 150°)
    Repetir:
        A ← ε-greedy(Q, S)
        Mover el brazo con A, observar R y S'
        Q(S, A) ← Q(S, A) + α [R + γ max_a' Q(S', a') − Q(S, A)]
        S ← S'
    hasta llegar al objetivo o agotar 150 movimientos
    Evaluar la política sin exploración (ε = 0)
```

## 6.2 Ejecución
Se entrenan 400 episodios hacia P2 con semilla fija, para que el resultado sea reproducible."""))
C.append(code(f"""CONFIG = {json.dumps({k: CFG[k] for k in ('alpha', 'eps0', 'eps_min', 'eps_decaimiento', 'episodios')})}

def entrenar(objetivo, semilla, config=CONFIG, params=params):
    \"\"\"Entrena un agente nuevo y devuelve una fila de métricas por episodio, más el agente.\"\"\"
    env = EntornoBrazo(params)
    agente = AgenteQ(env.n_estados, env.n_acciones, config['alpha'], params.gamma, np.random.default_rng(semilla))
    filas = []
    for k in range(config['episodios']):
        eps = epsilon_episodio(k, config['eps0'], config['eps_min'], config['eps_decaimiento'])
        ep = entrenar_episodio(env, agente, objetivo, eps)        # aprende (con exploración)
        ev = evaluar_politica(env, agente, objetivo)              # mide (sin exploración)
        filas.append({{'objetivo': objetivo, 'semilla': semilla, 'episodio': k + 1, 'epsilon': eps,
                      'pasos': ep['pasos'], 'recompensa_acumulada': ep['recompensa_acumulada'], 'exito': ep['exito'],
                      'greedy_exito': ev['exito'], 'greedy_pasos': ev['pasos']}})
    return pd.DataFrame(filas), agente, env

t0 = time.time()
d_p2, agente_p2, env_p2 = entrenar('P2', semilla=0)
print(f'400 episodios en {{time.time() - t0:.1f}} s')

fig, axs = plt.subplots(1, 3, figsize=(13, 3.6))
axs[0].plot(d_p2.episodio, d_p2.recompensa_acumulada, color=AZUL, lw=1); axs[0].axhline(104.1, ls='--', color=GRIS, lw=1)
axs[0].set(xlabel='Episodio', ylabel='Recompensa acumulada', title='Recompensa por episodio')
axs[1].plot(d_p2.episodio, d_p2.pasos, color=AZUL, lw=1); axs[1].axhline(25, ls='--', color=GRIS, lw=1)
axs[1].set(xlabel='Episodio', ylabel='Movimientos', title='Movimientos por episodio (mín. 25)')
axs[2].plot(d_p2.episodio, d_p2.epsilon, color=NARANJA, lw=1.5)
axs[2].set(xlabel='Episodio', ylabel='ε', title='Exploración ε')
plt.tight_layout(); plt.show()
conv = next(i + 1 for i in range(len(d_p2)) if d_p2.greedy_exito.values[i:].all())
print(f'Desde el episodio {{conv}} la política aprendida llega siempre. Camino final: {{d_p2.greedy_pasos.iloc[-1]}} movimientos (mínimo 25).')"""))
C.append(md("""**Interpretación:**
* **Episodios 1–15:** ε es alto y el agente se mueve casi al azar. Agota los 150 movimientos sin llegar y la recompensa es negativa.
* **Episodios 15–60:** empieza a encontrar el objetivo. Cada llegada propaga valor hacia atrás en la tabla Q, y los episodios se acortan.
* **Después:** la recompensa se estabiliza cerca de +100. Con ε = 0,05 todavía explora un poco, por eso las curvas tienen ruido.
* Desde el episodio 24 la política aprendida llega siempre, en **29 movimientos**: 4 más que el mínimo. La razón se analiza en la sección 9."""))

# ---------------------------------------------------------------- 7
C.append(md("""# 7. EXPERIMENTO COMPLETO: 4 OBJETIVOS

Un solo entrenamiento puede ser afortunado o desafortunado por el azar de la exploración. Para concluir con rigor, se repite el entrenamiento con **5 semillas** por objetivo y se grafica la **media** con una **banda** que cubre del percentil 10 al 90. Esta es la gráfica de **recompensa acumulada vs. episodios** que pide la rúbrica. El experimento versionado del repositorio usa 10 semillas."""))
C.append(code("""t0 = time.time()
d = pd.concat([entrenar(k, s)[0] for k in params.objetivos for s in range(5)], ignore_index=True)
print(f'20 entrenamientos en {time.time() - t0:.0f} s')

optimo = {'P1': 99.9, 'P2': 104.1, 'P3': 105.8, 'P4': 97.0}
fig, axs = plt.subplots(2, 2, figsize=(12, 7.5), sharex=True, sharey=True)
for ax, k in zip(axs.flat, ['P1', 'P2', 'P3', 'P4']):
    g = d[d.objetivo == k].groupby('episodio').recompensa_acumulada
    ax.fill_between(g.mean().index, g.quantile(.1), g.quantile(.9), color=AZUL_CLARO, lw=0)
    ax.plot(g.mean().index, g.mean(), color=AZUL, lw=2)
    ax.axhline(optimo[k], ls='--', color=GRIS, lw=1)
    ax.text(400, optimo[k] + 4, f'camino más corto: {optimo[k]}', ha='right', fontsize=8, color=GRIS)
    ax.set_title(k, loc='left', fontweight='bold'); ax.set_ylim(-200, 140)
for ax in axs[1]: ax.set_xlabel('Episodio')
for ax in axs[:, 0]: ax.set_ylabel('Recompensa acumulada')
fig.suptitle('Recompensa acumulada vs. episodios (SIMULADO, 5 semillas por objetivo)', x=0.02, ha='left', fontweight='bold')
plt.tight_layout(); plt.show()

minimos = {'P1': 21, 'P2': 25, 'P3': 33, 'P4': 18}
tabla = []
for (k, s), g in d.groupby(['objetivo', 'semilla']):
    ok = g.greedy_exito.values
    tabla.append({'Objetivo': k, 'Episodio de convergencia': next(i + 1 for i in range(len(ok)) if ok[i:].all()),
                  'Camino aprendido': g.greedy_pasos.iloc[-1], 'Mínimo': minimos[k],
                  'Éxito en los últimos 50 [%]': 100 * g.exito.tail(50).mean()})
display(pd.DataFrame(tabla).groupby('Objetivo').median().round(1))"""))
C.append(md("""**Interpretación:**
* Los cuatro objetivos se aprenden en **17 a 44 episodios** (mediana de 5 semillas) y después la política llega siempre: **100 % de éxito** en los últimos 50 episodios.
* **P4** es el más fácil: está más cerca de la pose inicial (18 movimientos mínimos). **P3** es el más lejano (33 movimientos).
* **P1 y P4** aprenden el camino más corto. **P2** queda 4 movimientos por encima y **P3**, 2 (sección 9)."""))

# ---------------------------------------------------------------- 8
C.append(md(f"""# 8. VISUALIZACIÓN DEL APRENDIZAJE

## 8.1 Política aprendida (P2)
Animación del brazo siguiendo la política aprendida en la sección 6, sin exploración. La línea clara es el recorrido de la punta."""))
C.append(code("""def animar_trayectoria(trayectoria, objetivo, titulo):
    \"\"\"Anima una lista de ángulos (q1, q2) dibujando el brazo con cinemática directa.\"\"\"
    tx, ty = params.objetivos[objetivo]
    fig, ax = plt.subplots(figsize=(5.6, 4.8)); plt.close(fig)
    ax.set_aspect('equal'); ax.set_xlim(-165, 165); ax.set_ylim(-55, 225); ax.axis('off')
    ax.add_patch(plt.Rectangle((-160, -50), 320, 270, fill=False, ec='#b3b3b3'))
    ax.add_patch(plt.Rectangle((-35, -42), 70, 70, fc='#efefef', ec='#b3b3b3'))
    for k, (px, py) in params.objetivos.items():
        ax.add_patch(plt.Circle((px, py), 8.1, fill=False, ec=NARANJA if k == objetivo else '#cccccc', lw=1.5))
        ax.text(px, py + 12, k, ha='center', fontsize=9, color='black' if k == objetivo else '#aaaaaa')
    estela, = ax.plot([], [], color=AZUL, alpha=0.35, lw=1.2)
    brazo, = ax.plot([], [], '-o', color=AZUL, lw=5, ms=7, mfc='white')
    texto = ax.set_title('', loc='left', fontsize=10)
    puntas = [cinematica_directa(*q)[1] for q in trayectoria]
    def cuadro(t):
        codo, punta = cinematica_directa(*trayectoria[t])
        brazo.set_data([0, codo[0], punta[0]], [0, codo[1], punta[1]])
        estela.set_data([p[0] for p in puntas[:t + 1]], [p[1] for p in puntas[:t + 1]])
        d = np.hypot(punta[0] - tx, punta[1] - ty)
        texto.set_text(f'{titulo}\\nmovimiento {t}/{len(trayectoria) - 1} · q = {trayectoria[t]} · d = {d:.1f} mm')
        return brazo, estela, texto
    return FuncAnimation(fig, cuadro, frames=len(trayectoria), interval=150)

ev = evaluar_politica(env_p2, agente_p2, 'P2')
anim = animar_trayectoria(ev['trayectoria'], 'P2', f"P2 · política aprendida ({ev['pasos']} movimientos)")
plt.rcParams['animation.embed_limit'] = 30
HTML(anim.to_jshtml(default_mode='once'))"""))
C.append(md(f"""## 8.2 Cómo cambia el comportamiento durante el aprendizaje
Cada animación muestra el brazo en los episodios **1, 20, 40 y 100** de un entrenamiento y, al final, la política aprendida. Al principio el brazo vaga al azar; después va cada vez más directo.

| P1 | P2 |
| :---: | :---: |
| ![P1]({RAW}/07_validacion/graficas/animacion_P1.gif) | ![P2]({RAW}/07_validacion/graficas/animacion_P2.gif) |
| **P3** | **P4** |
| ![P3]({RAW}/07_validacion/graficas/animacion_P3.gif) | ![P4]({RAW}/07_validacion/graficas/animacion_P4.gif) |

*Generadas con `05_simulacion/animacion.py` (semilla 0).*"""))

# ---------------------------------------------------------------- 9
C.append(md("""# 9. ANÁLISIS: VELOCIDAD DE APRENDIZAJE VS. CAMINO ÓPTIMO

En P2 el agente aprende un camino de 29 movimientos aunque el mínimo es 25, incluso con 3000 episodios. ¿Por qué, si el término de acercamiento no cambia la política óptima?

**Causa:** el término de acercamiento premia la reducción **inmediata** de la distancia en línea recta. Rumbo a P2, en q = (65°, 130°), seguir bajando el hombro acerca la punta en ese momento, aunque luego obligue a devolverse. La acción correcta (bajar el codo) casi no se exploró, así que su valor en la tabla quedó subestimado y el agente nunca la elige.

La teoría garantiza que el **óptimo** no cambia, pero no dice nada de qué tan rápido se encuentra con una exploración limitada. La celda compara, en P2 y con 3 semillas, el acercamiento fuerte (escala 10 mm, el actual) contra uno débil (escala 40 mm)."""))
C.append(code("""import copy
comparacion = []
for escala in (10, 40):
    p_mod = copy.deepcopy(params); p_mod.escala_phi = escala
    for s in range(3):
        dd = entrenar('P2', s, params=p_mod)[0]
        ok = dd.greedy_exito.values
        comparacion.append({'Escala del acercamiento [mm]': escala, 'Semilla': s,
                            'Episodios hasta llegar siempre': next(i + 1 for i in range(len(ok)) if ok[i:].all()),
                            'Movimientos hasta ese punto': int(dd.pasos.values[:next(i + 1 for i in range(len(ok)) if ok[i:].all())].sum()),
                            'Camino final (mín. 25)': dd.greedy_pasos.iloc[-1]})
cmp_df = pd.DataFrame(comparacion)
display(cmp_df.groupby('Escala del acercamiento [mm]').median(numeric_only=True).drop(columns='Semilla'))
print('Tiempo estimado en el robot a 0,3 s por movimiento:')
for escala, g in cmp_df.groupby('Escala del acercamiento [mm]'):
    print(f'  escala {escala} mm: {g["Movimientos hasta ese punto"].median() * 0.3 / 60:.0f} min hasta que la política llega siempre')"""))
C.append(md("""**Interpretación:**
* Con **acercamiento débil**, el agente encuentra un camino más corto (27 movimientos frente a 29), pero necesita unos 300 episodios en vez de 44 y más de 6 veces más movimientos.
* Con **acercamiento fuerte**, aprende a llegar mucho antes, con un camino algo más largo.
* En el robot cada movimiento cuesta tiempo real (servo, estabilización, lectura de la LDR). Por eso se elige el acercamiento fuerte. El barrido completo del repositorio (18 configuraciones, 4 objetivos, 5 semillas) confirma el compromiso: unas **6 veces menos movimientos** a cambio de 1–2 movimientos de más en promedio."""))

# ---------------------------------------------------------------- preguntas
C.append(md("""## Preguntas de Reflexión

1. **¿Por qué una tabla Q por objetivo es equivalente a incluir el objetivo en el estado?**

   R./ Porque el objetivo no cambia durante el episodio: ninguna transición pasa de un objetivo a otro. El MDP con estado $(q_1, q_2, k)$ se separa en cuatro MDP independientes, y en el caso tabular no hay generalización entre ellos. Cuatro tablas de 1147 × 4 contienen exactamente la misma información que una tabla de 4588 × 4.

2. **¿Qué pasaría si se eliminara la penalización de −1 por movimiento?**

   R./ El agente no tendría motivo para llegar rápido. Con $\\gamma = 0{,}95$ seguiría prefiriendo llegar antes por el descuento, pero la diferencia entre un camino corto y uno largo sería mucho menor y el aprendizaje más lento. La penalización por paso hace que el retorno máximo corresponda al camino más corto.

3. **Si el término de acercamiento no cambia la política óptima, ¿por qué P2 y P3 no aprenden el camino más corto?**

   R./ La invariancia de la política óptima es una propiedad del MDP, no del proceso de aprendizaje. Q-Learning converge a $Q^*$ solo si explora infinitamente todos los pares estado–acción. Con exploración finita (ε = 0,05 al final), el acercamiento empuja hacia la reducción inmediata de la distancia, y las acciones del camino óptimo que no la reducen al instante casi no se prueban. Su valor queda subestimado.

4. **¿Por qué el truncamiento a los 150 movimientos no se trata como estado terminal?**

   R./ Porque el brazo no llegó: el estado tiene futuro. Si se anulara el término $\\gamma \\max_{a'} Q(S', a')$, el agente aprendería que esos estados valen menos de lo que valen realmente, solo porque se acabó el tiempo. Un estado terminal es una propiedad del problema; el truncamiento es un límite práctico del experimento.

5. **¿Qué diferencias se esperan entre la simulación y el robot real?**

   R./ (a) Los servos SG90 tienen banda muerta, holgura e histéresis: el ángulo real difiere del ordenado y depende del sentido del movimiento, una violación leve de la propiedad de Markov. (b) La llegada se detecta con la LDR, sensible a la luz ambiente y a la alineación, no con una distancia exacta. (c) Cada movimiento tarda tiempo real. Por eso la simulación se usa para elegir hiperparámetros, y el agente aprende desde cero en el robot."""))

C.append(md("""# CONCLUSIONES Y SIGUIENTES PASOS

* El problema se formuló como un MDP de **1147 estados × 4 acciones** por objetivo, con una recompensa basada en potencial que no altera la política óptima.
* El agente de **Q-Learning tabular** aprende a llegar a los **cuatro objetivos** en simulación en unos 20–45 episodios, con 100 % de éxito al final.
* Se identificó un compromiso entre **velocidad de aprendizaje** y **optimalidad del camino**. Se eligió aprender rápido por el costo de tiempo en el robot.
* **Plan para el robot:** 100 episodios por objetivo, unas 2 horas en total a 0,3 s por movimiento (por medir).

**Siguientes pasos:**
1. **Calibración:** relación comando–ángulo de cada servo, tiempo por movimiento y umbral de la LDR.
2. **Firmware ESP32:** la misma lógica en C++, con registro serial de cada episodio.
3. **Entrenamiento en el robot** y curvas **experimentales** para comparar con la simulación.

## Referencias
* Material de la asignatura Diseño de Agentes Inteligentes 2026-2: Unidad 1_1 (p. 16, ε-greedy), Unidad 1_2 (pp. 4–23: propiedad de Markov, retorno, descuento), Unidad 2_3 (pp. 6–10: Q-Learning).
* R. S. Sutton y A. G. Barto, *Reinforcement Learning: An Introduction*, 2.ª ed., MIT Press, 2018.
* A. Y. Ng, D. Harada y S. Russell, «Policy invariance under reward transformations: theory and application to reward shaping», *ICML*, 1999."""))

nb = nbf.v4.new_notebook(cells=C, metadata={
    "colab": {"provenance": [], "name": "Robot2GDL_QLearning_Proceso.ipynb", "toc_visible": True},
    "kernelspec": {"name": "python3", "display_name": "Python 3"}, "language_info": {"name": "python"}})
salida = RAIZ / "05_simulacion" / "Robot2GDL_QLearning_Proceso.ipynb"
nbf.write(nb, salida)
print("Cuaderno:", salida.relative_to(RAIZ), "·", len(C), "celdas")
