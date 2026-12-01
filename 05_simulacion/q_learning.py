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
    def __init__(self, n_estados: int, n_acciones: int, alpha: float, gamma: float,
                 rng: np.random.Generator, q_inicial: float = 0.0):
        self.Q = np.full((n_estados, n_acciones), q_inicial, dtype=np.float64)
        self.alpha, self.gamma, self.rng = alpha, gamma, rng
        self.n_acciones = n_acciones

    def accion_greedy(self, s: int) -> int:
        fila = self.Q[s]
        mejores = np.flatnonzero(fila == fila.max())
        return int(self.rng.choice(mejores))

    def elegir_accion(self, s: int, epsilon: float) -> int:
        if self.rng.random() < epsilon:
            return int(self.rng.integers(self.n_acciones))   # explorar
        return self.accion_greedy(s)                          # explotar

    def actualizar(self, s: int, a: int, r: float, s_sig: int, terminal: bool) -> float:
        objetivo = r if terminal else r + self.gamma * self.Q[s_sig].max()
        error_td = objetivo - self.Q[s, a]
        self.Q[s, a] += self.alpha * error_td
        return float(error_td)


def epsilon_episodio(k: int, eps0: float, eps_min: float, decaimiento: float) -> float:
    """Decaimiento exponencial por episodio: eps_k = max(eps_min, eps0 * decaimiento^k)."""
    return max(eps_min, eps0 * decaimiento ** k)
