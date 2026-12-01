"""Construye el cuaderno de Colab que recorre todo el proceso (formato de las tareas del curso).

El cuaderno clona el repositorio público y usa el MISMO código de 05_simulacion (no duplica
el algoritmo), así que siempre coincide con la simulación versionada.

Uso: python3 05_simulacion/construir_cuaderno.py
Salida: 05_simulacion/Robot2GDL_QLearning_Proceso.ipynb (sin ejecutar; se ejecuta aparte)
"""
from pathlib import Path

import nbformat as nbf

RAIZ = Path(__file__).resolve().parents[1]
REPO = "https://github.com/sarahaleja/BrazoRobticoPlanar"
RAW = "https://raw.githubusercontent.com/sarahaleja/BrazoRobticoPlanar/main"
COLAB = "https://colab.research.google.com/github/sarahaleja/BrazoRobticoPlanar/blob/main/05_simulacion/Robot2GDL_QLearning_Proceso.ipynb"

md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
celdas = [
md(f"""# **Proyecto: Agente Q-Learning para un brazo robótico planar de 2 GDL**

**Diseño de Agentes Inteligentes 2026-2 · Ingeniería Física · Universidad del Cauca**
**Autora:** Sarah Alejandra Cabeza Longo · **Entrega:** 9 de diciembre de 2026

[![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)]({COLAB}) · Repositorio: {REPO}

---

## Objetivos
1. Formular el problema de alcance (*reaching task*) del brazo como un **Proceso de Decisión de Markov** (MDP).
2. Diseñar el **entorno**, las **recompensas** y las **penalizaciones**.
3. Implementar **Q-Learning tabular** con política **ε-greedy** (Unidad 2_3, p. 6).
4. Entrenar al agente en simulación para los **cuatro objetivos** y analizar las **curvas de recompensa acumulada vs. episodios**.
5. Visualizar el aprendizaje con animaciones del brazo.

> **Restricción del enunciado:** no se usa cinemática inversa. La cinemática directa solo estima la posición de la punta.
> Todos los resultados de este cuaderno son **SIMULADOS**; los experimentales se obtienen con el robot (ESP32)."""),
md("## 0. Preparación\nClona el repositorio del proyecto y carga sus módulos. El cuaderno no copia el algoritmo: usa el código versionado de `05_simulacion/`."),
code("""import os, sys, subprocess
from pathlib import Path
REPO_DIR = Path(os.environ.get('ROBOT2GDL_REPO', 'BrazoRobticoPlanar'))
if not (REPO_DIR / 'config' / 'robot_params.json').exists():
    subprocess.run(['git', 'clone', '-q', '--depth', '1', '""" + REPO + """.git', str(REPO_DIR)], check=True)
sys.path.insert(0, str(REPO_DIR / '05_simulacion'))
sys.path.insert(0, str(REPO_DIR / '04_modelado' / 'scripts'))

import json, inspect
import numpy as np, pandas as pd
import matplotlib.pyplot as plt
from IPython.display import Markdown, display
from entorno import EntornoBrazo, Parametros
from q_learning import AgenteQ, epsilon_episodio
from experimentos import correr
import verificar_alcanzabilidad as va
plt.rcParams.update({'figure.dpi': 110, 'axes.spines.top': False, 'axes.spines.right': False})
AZUL, NARANJA, GRIS = '#257de0', '#f47230', '#666666'
print('Repositorio listo:', REPO_DIR.name)"""),

md("""## 1. Descripción del sistema
| Elemento | Valor |
|---|---|
| Eslabones | L1 = L2 = 100 mm (impresos en PLA) |
| Actuadores | 2 servos SG90: hombro q1 ∈ [0°, 180°], codo q2 ∈ [0°, 150°] |
| Posición inicial | q = (90°, 150°) |
| Tablero | 320 × 270 mm, origen en el eje del hombro |
| Objetivos | P1 (−120, 120), P2 (0, 180), P3 (120, 120), P4 (0, 100) mm |
| Detección de llegada | **LDR en la punta del eslabón 2**, **LED en el botón objetivo** |
| Controlador | ESP32 (el agente se ejecuta allí) |

Los parámetros se leen de la fuente única `config/robot_params.json`; cada valor indica si está verificado o es provisional."""),
code("""p = json.loads((REPO_DIR / 'config' / 'robot_params.json').read_text(encoding='utf-8'))
filas = [('L1 [mm]', p['geometria']['L1_mm']), ('L2 [mm]', p['geometria']['L2_mm']),
         ('Rango q1 [°]', p['articulaciones']['q1_rango_deg']), ('Rango q2 [°]', p['articulaciones']['q2_rango_deg']),
         ('Pose inicial [°]', p['articulaciones']['q_inicial_deg'])]
display(pd.DataFrame([(n, d['valor'], d['estado']) for n, d in filas], columns=['Parámetro', 'Valor', 'Estado']))"""),

md(r"""## 2. Cinemática directa y espacio de trabajo
La posición de la punta se **estima** a partir de los ángulos (q2 medido respecto al eslabón 1):

$$x = L_1\cos q_1 + L_2\cos(q_1+q_2), \qquad y = L_1\sin q_1 + L_2\sin(q_1+q_2) \quad [\mathrm{mm}]$$

Con pasos de 5° hay 37 × 31 = **1147 estados**. La celda siguiente dibuja todas las posiciones alcanzables de la punta, la pose inicial y los objetivos. Es un barrido de cinemática directa usado solo como análisis."""),
code("""res = va.analizar(va.cargar_parametros())
env = EntornoBrazo()
pts = np.array([env.cinematica_directa((i1, i2)) for i1 in range(env.N1) for i2 in range(env.N2)])
fig, ax = plt.subplots(figsize=(7, 5.6))
ax.add_patch(plt.Rectangle((-160, -50), 320, 270, fill=False, ec='#b3b3b3'))
ax.scatter(pts[:, 0], pts[:, 1], s=3, color='#9dc8f7', label='posiciones de la punta (malla de 5°)')
q0 = env.s0; (xe, ye) = (100*np.cos(np.deg2rad(90)), 100*np.sin(np.deg2rad(90))); xp, yp = env.cinematica_directa(q0)
ax.plot([0, xe, xp], [0, ye, yp], '-o', color=AZUL, lw=4, mfc='white', label='pose inicial (90°, 150°)')
for k, (tx, ty) in env.p.objetivos.items():
    ax.add_patch(plt.Circle((tx, ty), 8.1, fill=False, ec=NARANJA, lw=1.5)); ax.text(tx, ty + 12, k, ha='center', fontweight='bold')
ax.set_aspect('equal'); ax.set_xlabel('x [mm]'); ax.set_ylabel('y [mm]'); ax.legend(loc='lower right', fontsize=8)
ax.set_title('Espacio de trabajo discretizado y objetivos (TEÓRICO)', loc='left'); plt.show()
display(pd.DataFrame([{'Objetivo': k, 'Distancia mínima a la malla [mm]': o['dmin_discreto_mm'],
                       'Estado más cercano (q1, q2) [°]': tuple(o['q_mas_cercano_deg'])} for k, o in res['objetivos'].items()]))"""),

md("""## 3. El MDP: estados, acciones y transición
- **Estado:** s = (i1, i2), con q1 = 5·i1 y q2 = 5·i2. Índice plano s = i1·31 + i2 (igual en el ESP32).
- **Acciones (4):** 0 = hombro +5°, 1 = hombro −5°, 2 = codo +5°, 3 = codo −5°.
- **Transición:** determinista en simulación. Si la acción saldría del rango del servo, el brazo **no se mueve**.
- **Objetivos:** una tabla Q por objetivo. Formalmente, el objetivo k es parte del estado y no cambia durante el episodio.
- **Propiedad de Markov** (Unidad 1_2, p. 4): la siguiente pose depende solo de la pose actual y de la acción."""),
code("""env = EntornoBrazo()
print(f'Estados: {env.n_estados}  |  Acciones: {env.n_acciones}  |  Estado inicial: {env.s0} -> q = {env.angulos(env.s0)}')
env.reset('P2')
for a, nombre in [(0, 'hombro +5°'), (3, 'codo -5°'), (2, 'codo +5°'), (2, 'codo +5° (contra el tope)')]:
    r = env.step(a)
    print(f'{nombre:28s} -> q = {env.angulos(r.estado)}  recompensa = {r.recompensa:+.2f}  {r.componentes}')"""),

md(r"""## 4. Recompensas y penalizaciones
| Qué pasa | Puntos | Para qué sirve |
|---|---|---|
| Cada movimiento | −1 | Premia llegar con pocos movimientos |
| Intentar pasar el tope del servo | −5 (el brazo no se mueve) | Evita gastar pasos contra los límites |
| Llegar al objetivo | +100 | Llegar pesa más que cualquier intento fallido |
| Acercarse o alejarse | $F=\gamma\Phi(s')-\Phi(s)$, $\Phi=-d/10\,\mathrm{mm}$ | Orienta la búsqueda sin cambiar cuál es el mejor camino |

El término de acercamiento tiene **forma de potencial** (Ng, Harada y Russell, 1999). Por eso la política óptima es la misma con o sin él.
**Fin del episodio:** llegar (en simulación, a ≤ 5 mm; en el robot, la LDR detecta el LED) o agotar 150 movimientos. Agotar los movimientos **no** cuenta como llegar.

La celda calcula los puntos del camino más corto a cada objetivo y los compara con un fallo."""),
code("""filas = []
for k in env.p.objetivos:
    meta = [(a, b) for a in range(env.N1) for b in range(env.N2) if env.es_meta((a, b), k)][0]
    env.reset(k)
    acciones = ([0 if meta[0] > env.s0[0] else 1] * abs(meta[0] - env.s0[0]) +
                [2 if meta[1] > env.s0[1] else 3] * abs(meta[1] - env.s0[1]))
    G = sum(env.step(a).recompensa for a in acciones)
    filas.append({'Objetivo': k, 'Punto de llegada (q1, q2) [°]': env.angulos(meta), 'Movimientos mínimos': len(acciones),
                  'Puntos del camino más corto': round(G, 1)})
env.reset('P3'); G_fallo = sum(env.step(2).recompensa for _ in range(150))
display(pd.DataFrame(filas)); print(f'Fallo (150 movimientos contra el tope): {G_fallo:.1f} puntos')"""),

md(r"""## 5. El agente: Q-Learning tabular
Regla de actualización (Unidad 2_3, p. 6):

$$Q(S_t,A_t)\leftarrow Q(S_t,A_t)+\alpha\left[R_{t+1}+\gamma\max_{a'}Q(S_{t+1},a')-Q(S_t,A_t)\right]$$

- **ε-greedy** (Unidad 1_1, p. 16): con probabilidad ε se explora al azar; si no, se elige la mejor acción conocida. ε decae como $\varepsilon_k=\max(0{,}05,\ 0{,}98^k)$.
- En un estado **terminal** el objetivo es solo $R$. En un **truncamiento** (se agotaron los movimientos) se sigue haciendo *bootstrap*.
- Valores: α = 0,3, γ = 0,95.

Este es el código del agente, tal como está en el repositorio:"""),
code("print(inspect.getsource(AgenteQ)); print(inspect.getsource(epsilon_episodio))"),

md("## 6. Entrenamiento de un objetivo (P2)\nUna corrida con semilla fija: 400 episodios hacia P2. Se registran la recompensa acumulada y los movimientos de cada episodio."),
code("""cfg = json.loads((REPO_DIR / '05_simulacion' / 'config' / 'base.json').read_text(encoding='utf-8'))
d1 = pd.DataFrame(correr('P2', 0, cfg, Parametros.desde_json()))
fig, axs = plt.subplots(1, 2, figsize=(11, 3.6))
axs[0].plot(d1.episodio, d1.recompensa_acumulada, color=AZUL, lw=1.2); axs[0].axhline(104.1, ls='--', color=GRIS, lw=1)
axs[0].set(xlabel='Episodio', ylabel='Recompensa acumulada', title='P2: recompensa por episodio')
axs[1].plot(d1.episodio, d1.pasos, color=AZUL, lw=1.2); axs[1].axhline(25, ls='--', color=GRIS, lw=1)
axs[1].set(xlabel='Episodio', ylabel='Movimientos', title='P2: movimientos por episodio (mínimo 25)')
plt.tight_layout(); plt.show()
conv = next(i + 1 for i in range(len(d1)) if d1.greedy_exito.values[i:].all())
print(f'La política aprendida llega siempre desde el episodio {conv}; camino final: {d1.greedy_pasos.iloc[-1]} movimientos')"""),

md("## 7. Experimento completo: 4 objetivos × 5 semillas\nMisma configuración en los cuatro objetivos, con 5 semillas (el experimento versionado usa 10). La línea es la media y la banda cubre los percentiles 10–90."),
code("""semillas = [0, 1, 2, 3, 4]
d = pd.DataFrame([f for k in env.p.objetivos for s in semillas for f in correr(k, s, cfg, Parametros.desde_json())])
optimo = {'P1': 99.9, 'P2': 104.1, 'P3': 105.8, 'P4': 97.0}
fig, axs = plt.subplots(2, 2, figsize=(11, 7), sharex=True, sharey=True)
for ax, k in zip(axs.flat, ['P1', 'P2', 'P3', 'P4']):
    g = d[d.objetivo == k].groupby('episodio').recompensa_acumulada
    ax.fill_between(g.mean().index, g.quantile(.1), g.quantile(.9), color='#b6d5f8', lw=0)
    ax.plot(g.mean().index, g.mean(), color=AZUL, lw=2); ax.axhline(optimo[k], ls='--', color=GRIS, lw=1)
    ax.set_title(k, loc='left', fontweight='bold'); ax.set_ylim(-200, 140)
for ax in axs[1]: ax.set_xlabel('Episodio')
for ax in axs[:, 0]: ax.set_ylabel('Recompensa acumulada')
fig.suptitle('Recompensa acumulada vs. episodios (SIMULADO, 5 semillas)', x=0.02, ha='left', fontweight='bold')
plt.tight_layout(); plt.show()

resumen = []
for (k, s), g in d.groupby(['objetivo', 'semilla']):
    ok = g.sort_values('episodio').greedy_exito.values
    resumen.append({'Objetivo': k, 'Episodio de convergencia': next(i + 1 for i in range(len(ok)) if ok[i:].all()),
                    'Camino aprendido': g.greedy_pasos.iloc[-1], 'Éxito últimos 50 [%]': 100 * g.exito.tail(50).mean()})
display(pd.DataFrame(resumen).groupby('Objetivo').median().round(1))"""),

md(f"""## 8. Animación del aprendizaje
Cada animación muestra el brazo en los episodios 1, 20, 40 y 100 y, al final, la política aprendida sin exploración. La línea clara es el recorrido de la punta.

| P1 | P2 |
|---|---|
| ![P1]({RAW}/07_validacion/graficas/animacion_P1.gif) | ![P2]({RAW}/07_validacion/graficas/animacion_P2.gif) |
| **P3** | **P4** |
| ![P3]({RAW}/07_validacion/graficas/animacion_P3.gif) | ![P4]({RAW}/07_validacion/graficas/animacion_P4.gif) |

Para regenerar una animación en este cuaderno (tarda alrededor de un minuto), cambia `REGENERAR` a `True`:"""),
code("""REGENERAR = False
if REGENERAR:
    from animacion import animar
    from IPython.display import Video
    animar('P2', cfg, 0)
    display(Video(str(REPO_DIR / '07_validacion' / 'graficas' / 'animacion_P2.mp4'), embed=True, width=520))"""),

md("""## 9. Resultados y discusión
- El agente **aprende a llegar a los cuatro objetivos** en 20 a 40 episodios (mediana) y después llega siempre.
- **P1 y P4** convergen al camino más corto. **P2 y P3** llegan con 3–4 movimientos de más, aun con 3000 episodios.
  **Causa:** el término de acercamiento empuja hacia la reducción *inmediata* de la distancia. Rumbo a P2, el hombro se pasa del objetivo y luego vuelve, y la acción correcta casi no se explora.
- **Compromiso velocidad–optimalidad** (barrido de 18 configuraciones): con un acercamiento débil o nulo el agente sí encuentra el óptimo, pero necesita **unas 6 veces más movimientos**. En el robot eso significa horas de entrenamiento en lugar de minutos. Por eso se mantiene el acercamiento fuerte.
- **Plan para el robot:** 100 episodios por objetivo (≈ 2 h en total a 0,3 s por movimiento, por medir).

**Limitaciones:** la simulación supone servos exactos y llegada por distancia ≤ 5 mm. El robot tendrá error angular del SG90 y detección por la LDR."""),
md("""## 10. Siguientes pasos
1. **Calibración:** relación comando–ángulo de cada servo, tiempo por movimiento y umbral de la LDR (luz ambiente con LED encendido y apagado).
2. **Firmware ESP32:** la misma lógica en C++ (tabla Q por objetivo, ε-greedy, recompensas), con registro serial de cada episodio.
3. **Entrenamiento en el robot** y curvas **experimentales** para comparar con estas simulaciones.

**Referencias:** material de la asignatura (Unidad 1_1 p. 16; Unidad 1_2 pp. 4, 17–23; Unidad 2_3 p. 6). R. S. Sutton y A. G. Barto, *Reinforcement Learning: An Introduction*, 2.ª ed., 2018. A. Y. Ng, D. Harada y S. Russell, «Policy invariance under reward transformations», ICML 1999."""),
]

nb = nbf.v4.new_notebook(cells=celdas, metadata={
    "colab": {"provenance": [], "name": "Robot2GDL_QLearning_Proceso.ipynb"},
    "kernelspec": {"name": "python3", "display_name": "Python 3"}, "language_info": {"name": "python"}})
salida = RAIZ / "05_simulacion" / "Robot2GDL_QLearning_Proceso.ipynb"
nbf.write(nb, salida)
print("Cuaderno:", salida.relative_to(RAIZ))
