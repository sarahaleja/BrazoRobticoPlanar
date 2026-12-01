"""Agente Q-Learning tabular (regla de REF-U2_3-p6), explícito y sin librerías de RL.

    Q(S,A) <- Q(S,A) + alpha * [R + gamma * max_a' Q(S',a') - Q(S,A)]

- Una tabla Q de n_estados x n_acciones por objetivo (D-01), indexada s = i1*N2 + i2.
- Política epsilon-greedy con desempate aleatorio (REF-U1_1-p16).
- En un estado terminal el objetivo es solo R (no hay futuro). En un truncamiento
  (se agotaron los pasos) SÍ se hace bootstrap: el estado no es terminal.
"""
from __future__ import annotations

import numpy as np


class AgenteQ:
    """Agente con una tabla Q: una fila por estado (1147) y una columna por acción (4)."""

    def __init__(self, n_estados: int, n_acciones: int, alpha: float, gamma: float,
                 rng: np.random.Generator, q_inicial: float = 0.0):
        # La tabla Q empieza en q_inicial (0): el agente todavía no sabe nada
        self.Q = np.full((n_estados, n_acciones), q_inicial, dtype=np.float64)
        self.alpha, self.gamma, self.rng = alpha, gamma, rng
        self.n_acciones = n_acciones

    def accion_greedy(self, s: int) -> int:
        """Explotar: la acción con el mayor Q en el estado s; si hay empate, una de ellas al azar."""
        fila = self.Q[s]
        mejores = np.flatnonzero(fila == fila.max())
        return int(self.rng.choice(mejores))

    def elegir_accion(self, s: int, epsilon: float) -> int:
        """Política epsilon-greedy: con probabilidad epsilon explora al azar; si no, explota."""
        if self.rng.random() < epsilon:
            return int(self.rng.integers(self.n_acciones))   # explorar
        return self.accion_greedy(s)                          # explotar

    def actualizar(self, s: int, a: int, r: float, s_sig: int, terminal: bool) -> float:
        """Regla de Q-Learning. Devuelve el error TD (cuánto se equivocaba la estimación)."""
        # Objetivo TD: recompensa + valor descontado de la mejor acción en el siguiente estado
        # (si el estado siguiente es terminal no hay futuro: el objetivo es solo r)
        objetivo = r if terminal else r + self.gamma * self.Q[s_sig].max()
        error_td = objetivo - self.Q[s, a]
        # Mover Q(s, a) una fracción alpha hacia el objetivo
        self.Q[s, a] += self.alpha * error_td
        return float(error_td)


def epsilon_episodio(k: int, eps0: float, eps_min: float, decaimiento: float) -> float:
    """Decaimiento exponencial por episodio: eps_k = max(eps_min, eps0 * decaimiento^k)."""
    return max(eps_min, eps0 * decaimiento ** k)


def entrenar_episodio(env, agente: AgenteQ, objetivo: str, epsilon: float) -> dict:
    """Un episodio de entrenamiento: desde la pose inicial hasta llegar o agotar los movimientos.

    En cada movimiento: elegir acción (epsilon-greedy) -> el entorno responde -> actualizar Q.
    """
    s = env.reset(objetivo)
    G, choques, trayectoria = 0.0, 0, [env.angulos(s)]
    while True:
        si = env.indice_plano(s)                       # fila de la tabla Q del estado actual
        a = agente.elegir_accion(si, epsilon)          # 1) elegir acción
        r = env.step(a)                                # 2) el entorno responde
        agente.actualizar(si, a, r.recompensa, env.indice_plano(r.estado), r.terminado)  # 3) aprender
        G += r.recompensa                              # recompensa acumulada del episodio
        choques += r.componentes["limite"] != 0
        s = r.estado
        trayectoria.append(env.angulos(s))
        if r.terminado or r.truncado:                  # 4) fin del episodio
            break
    return {"pasos": env.t, "recompensa_acumulada": G, "exito": r.terminado,
            "distancia_final_mm": r.distancia_mm, "choques_limite": choques, "trayectoria": trayectoria}


def evaluar_politica(env, agente: AgenteQ, objetivo: str) -> dict:
    """Recorrido SIN exploración (epsilon = 0): mide lo que el agente ya aprendió."""
    s = env.reset(objetivo)
    G, trayectoria = 0.0, [env.angulos(s)]
    for _ in range(env.p.max_pasos):
        r = env.step(agente.accion_greedy(env.indice_plano(s)))
        G += r.recompensa
        s = r.estado
        trayectoria.append(env.angulos(s))
        if r.terminado:
            break
    return {"exito": r.terminado, "pasos": env.t, "recompensa": G,
            "distancia_mm": r.distancia_mm, "trayectoria": trayectoria}
