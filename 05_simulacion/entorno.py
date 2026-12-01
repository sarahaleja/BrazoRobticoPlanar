"""Entorno simulado del brazo planar 2GDL (MDP de 04_modelado/MDP.md).

Solo define el mundo: estados, transiciones, recompensa y fin del episodio.
No contiene el agente ni el aprendizaje (05_simulacion/q_learning.py, pendiente).
Restricción del enunciado: no usa cinemática inversa; la posición de la punta se
estima con cinemática directa a partir de los ángulos.

Convenciones (iguales a las del firmware):
  - estado s = (i1, i2), q1 = 5*i1 [deg], q2 = 5*i2 [deg]; índice plano s = i1*N2 + i2
  - acciones: 0 = q1 +5°, 1 = q1 -5°, 2 = q2 +5°, 3 = q2 -5°
  - q2 se mide relativo al eslabón 1 (D-05)
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[1]


def _v(d):
    return d["valor"]


@dataclass
class Parametros:
    L1: float
    L2: float
    dq: float
    q1_rango: tuple
    q2_rango: tuple
    q_inicial: tuple
    objetivos: dict
    acciones: list
    gamma: float
    max_pasos: int
    tolerancia: float
    r_paso: float
    r_meta: float
    r_limite: float
    escala_phi: float
    usar_aproximacion: bool

    @classmethod
    def desde_json(cls, ruta: Path = RAIZ / "config" / "robot_params.json") -> "Parametros":
        p = json.loads(Path(ruta).read_text(encoding="utf-8"))
        g, a, m, e = p["geometria"], p["articulaciones"], p["mdp_preliminar"], p["entorno"]
        return cls(
            L1=_v(g["L1_mm"]), L2=_v(g["L2_mm"]), dq=m["delta_q_deg"],
            q1_rango=tuple(_v(a["q1_rango_deg"])), q2_rango=tuple(_v(a["q2_rango_deg"])),
            q_inicial=tuple(_v(a["q_inicial_deg"])),
            objetivos={k: tuple(v) for k, v in p["objetivos_mm"].items() if k.startswith("P")},
            acciones=[tuple(x) for x in _v(e["acciones"])],
            gamma=m["gamma"], max_pasos=m["max_pasos_episodio"],
            tolerancia=_v(e["tolerancia_exito_mm"]), r_paso=_v(e["recompensa_paso"]),
            r_meta=_v(e["recompensa_meta"]), r_limite=_v(e["penalizacion_limite"]),
            escala_phi=_v(e["escala_potencial_mm"]), usar_aproximacion=_v(e["usar_aproximacion"]),
        )


@dataclass
class Paso:
    """Resultado de una transición. `componentes` desglosa la recompensa."""
    estado: tuple
    recompensa: float
    terminado: bool          # llegó al objetivo (estado terminal)
    truncado: bool           # se agotaron los pasos (NO es terminal: se sigue haciendo bootstrap)
    distancia_mm: float
    componentes: dict = field(default_factory=dict)


class EntornoBrazo:
    def __init__(self, params: Parametros | None = None):
        self.p = params or Parametros.desde_json()
        p = self.p
        self.N1 = int(round((p.q1_rango[1] - p.q1_rango[0]) / p.dq)) + 1
        self.N2 = int(round((p.q2_rango[1] - p.q2_rango[0]) / p.dq)) + 1
        self.n_estados = self.N1 * self.N2
        self.n_acciones = len(p.acciones)
        self.s0 = self.indices(*p.q_inicial)
        self.objetivo = None
        self.estado = None
        self.t = 0

    # --- geometría -------------------------------------------------------
    def angulos(self, s):
        i1, i2 = s
        return self.p.q1_rango[0] + i1 * self.p.dq, self.p.q2_rango[0] + i2 * self.p.dq

    def indices(self, q1, q2):
        return (int(round((q1 - self.p.q1_rango[0]) / self.p.dq)),
                int(round((q2 - self.p.q2_rango[0]) / self.p.dq)))

    def indice_plano(self, s):
        return s[0] * self.N2 + s[1]

    def cinematica_directa(self, s):
        q1, q2 = np.deg2rad(self.angulos(s))
        return (self.p.L1 * np.cos(q1) + self.p.L2 * np.cos(q1 + q2),
                self.p.L1 * np.sin(q1) + self.p.L2 * np.sin(q1 + q2))

    def distancia(self, s, objetivo=None):
        tx, ty = self.p.objetivos[objetivo or self.objetivo]
        x, y = self.cinematica_directa(s)
        return float(np.hypot(x - tx, y - ty))

    def es_meta(self, s, objetivo=None):
        return self.distancia(s, objetivo) <= self.p.tolerancia

    def potencial(self, s, terminal=False):
        """Phi(s) = -d(s)/escala; Phi(terminal) = 0."""
        return 0.0 if terminal else -self.distancia(s) / self.p.escala_phi

    # --- dinámica --------------------------------------------------------
    def reset(self, objetivo: str):
        if objetivo not in self.p.objetivos:
            raise ValueError(f"objetivo desconocido: {objetivo}")
        self.objetivo, self.estado, self.t = objetivo, self.s0, 0
        return self.estado

    def step(self, accion: int) -> Paso:
        if self.estado is None:
            raise RuntimeError("llamar reset() antes de step()")
        eje, delta = self.p.acciones[accion]
        i1, i2 = self.estado
        n1, n2 = (i1 + int(delta / self.p.dq), i2) if eje == "q1" else (i1, i2 + int(delta / self.p.dq))
        fuera = not (0 <= n1 < self.N1 and 0 <= n2 < self.N2)
        s, s_sig = self.estado, (self.estado if fuera else (n1, n2))
        self.t += 1

        terminado = self.es_meta(s_sig)
        comp = {"paso": self.p.r_paso,
                "limite": self.p.r_limite if fuera else 0.0,
                "meta": self.p.r_meta if terminado else 0.0,
                "aproximacion": 0.0}
        if self.p.usar_aproximacion:
            comp["aproximacion"] = self.p.gamma * self.potencial(s_sig, terminado) - self.potencial(s)
        truncado = (not terminado) and self.t >= self.p.max_pasos
        self.estado = s_sig
        return Paso(s_sig, float(sum(comp.values())), terminado, truncado, self.distancia(s_sig), comp)
