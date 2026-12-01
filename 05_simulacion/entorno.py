"""Entorno simulado del brazo planar 2GDL (MDP de 04_modelado/MDP.md).

Solo define el mundo: estados, transiciones, recompensa y fin del episodio.
El agente está en q_learning.py.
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

# Carpeta raíz del repositorio (en un cuaderno no existe __file__: se usa la carpeta actual)
RAIZ = Path(__file__).resolve().parents[1] if "__file__" in globals() else Path(".")


def _v(d):
    """Cada parámetro de robot_params.json guarda {'valor': ..., 'estado': ...}; aquí se toma el valor."""
    return d["valor"]


@dataclass
class Parametros:
    """Todos los números del problema, leídos de la fuente única config/robot_params.json."""
    L1: float                # longitud del eslabón 1 [mm]
    L2: float                # longitud del eslabón 2 [mm]
    dq: float                # tamaño del paso angular [grados]
    q1_rango: tuple          # (mín, máx) del hombro [grados]
    q2_rango: tuple          # (mín, máx) del codo [grados]
    q_inicial: tuple         # pose inicial fija (q1, q2) [grados]
    objetivos: dict          # {'P1': (x, y), ...} [mm], origen en el eje del hombro
    acciones: list           # [('q1', +5), ('q1', -5), ('q2', +5), ('q2', -5)]
    gamma: float             # factor de descuento
    max_pasos: int           # movimientos máximos por episodio
    tolerancia: float        # distancia para considerar que llegó (simulación) [mm]
    r_paso: float            # recompensa por cada movimiento
    r_meta: float            # recompensa al llegar
    r_limite: float          # penalización por intentar pasar el tope del servo
    escala_phi: float        # escala del potencial de acercamiento [mm]
    usar_aproximacion: bool  # activar el término de acercamiento

    @classmethod
    def desde_dict(cls, p: dict) -> "Parametros":
        """Construye los parámetros a partir del contenido de robot_params.json (ya leído)."""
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

    @classmethod
    def desde_json(cls, ruta: Path | None = None) -> "Parametros":
        """Lee config/robot_params.json y construye los parámetros."""
        ruta = ruta or RAIZ / "config" / "robot_params.json"
        return cls.desde_dict(json.loads(Path(ruta).read_text(encoding="utf-8")))


@dataclass
class Paso:
    """Lo que devuelve el entorno después de cada movimiento."""
    estado: tuple            # nueva pose (i1, i2)
    recompensa: float        # recompensa total de este movimiento
    terminado: bool          # llegó al objetivo (estado terminal)
    truncado: bool           # se agotaron los movimientos (NO es terminal: se sigue haciendo bootstrap)
    distancia_mm: float      # distancia de la punta al objetivo después del movimiento [mm]
    componentes: dict = field(default_factory=dict)   # desglose de la recompensa


class EntornoBrazo:
    """El brazo virtual: recibe una acción, mueve las articulaciones y devuelve la recompensa."""

    def __init__(self, params: Parametros | None = None):
        self.p = params or Parametros.desde_json()
        p = self.p
        # Número de valores posibles de cada articulación: 0..180° en pasos de 5° -> 37; 0..150° -> 31
        self.N1 = int(round((p.q1_rango[1] - p.q1_rango[0]) / p.dq)) + 1
        self.N2 = int(round((p.q2_rango[1] - p.q2_rango[0]) / p.dq)) + 1
        self.n_estados = self.N1 * self.N2          # 37 x 31 = 1147 estados
        self.n_acciones = len(p.acciones)           # 4 acciones
        self.s0 = self.indices(*p.q_inicial)        # pose inicial como índices: (90°, 150°) -> (18, 30)
        self.objetivo = None
        self.estado = None
        self.t = 0                                  # movimientos hechos en el episodio actual

    # --- geometría -------------------------------------------------------
    def angulos(self, s):
        """Índices (i1, i2) -> ángulos (q1, q2) en grados."""
        i1, i2 = s
        return self.p.q1_rango[0] + i1 * self.p.dq, self.p.q2_rango[0] + i2 * self.p.dq

    def indices(self, q1, q2):
        """Ángulos en grados -> índices (i1, i2)."""
        return (int(round((q1 - self.p.q1_rango[0]) / self.p.dq)),
                int(round((q2 - self.p.q2_rango[0]) / self.p.dq)))

    def indice_plano(self, s):
        """(i1, i2) -> número de fila de la tabla Q (0..1146). Misma fórmula que en el ESP32."""
        return s[0] * self.N2 + s[1]

    def cinematica_directa(self, s):
        """Posición estimada de la punta (x, y) [mm] a partir de los ángulos. No hay cinemática inversa."""
        q1, q2 = np.deg2rad(self.angulos(s))
        return (self.p.L1 * np.cos(q1) + self.p.L2 * np.cos(q1 + q2),
                self.p.L1 * np.sin(q1) + self.p.L2 * np.sin(q1 + q2))

    def distancia(self, s, objetivo=None):
        """Distancia euclidiana de la punta al objetivo [mm]."""
        tx, ty = self.p.objetivos[objetivo or self.objetivo]
        x, y = self.cinematica_directa(s)
        return float(np.hypot(x - tx, y - ty))

    def es_meta(self, s, objetivo=None):
        """En simulación, 'llegó' = la punta queda a una distancia <= tolerancia (5 mm)."""
        return self.distancia(s, objetivo) <= self.p.tolerancia

    def potencial(self, s, terminal=False):
        """Potencial de acercamiento Phi(s) = -d(s)/escala; vale 0 en el estado terminal."""
        return 0.0 if terminal else -self.distancia(s) / self.p.escala_phi

    # --- dinámica --------------------------------------------------------
    def reset(self, objetivo: str):
        """Empieza un episodio: brazo en la pose inicial, objetivo elegido, contador en cero."""
        if objetivo not in self.p.objetivos:
            raise ValueError(f"objetivo desconocido: {objetivo}")
        self.objetivo, self.estado, self.t = objetivo, self.s0, 0
        return self.estado

    def step(self, accion: int) -> Paso:
        """Ejecuta una acción y devuelve la nueva pose, la recompensa y si el episodio terminó."""
        if self.estado is None:
            raise RuntimeError("llamar reset() antes de step()")
        # 1) Qué articulación se mueve y hacia dónde: ('q1', +5) sube el hombro 5°, etc.
        eje, delta = self.p.acciones[accion]
        i1, i2 = self.estado
        n1, n2 = (i1 + int(delta / self.p.dq), i2) if eje == "q1" else (i1, i2 + int(delta / self.p.dq))
        # 2) Si el movimiento sale del rango del servo, el brazo se queda donde estaba
        fuera = not (0 <= n1 < self.N1 and 0 <= n2 < self.N2)
        s, s_sig = self.estado, (self.estado if fuera else (n1, n2))
        self.t += 1

        # 3) ¿Llegó? (estado terminal)
        terminado = self.es_meta(s_sig)
        # 4) Recompensa = paso + límite + meta + acercamiento
        comp = {"paso": self.p.r_paso,
                "limite": self.p.r_limite if fuera else 0.0,
                "meta": self.p.r_meta if terminado else 0.0,
                "aproximacion": 0.0}
        if self.p.usar_aproximacion:
            comp["aproximacion"] = self.p.gamma * self.potencial(s_sig, terminado) - self.potencial(s)
        # 5) ¿Se agotaron los movimientos sin llegar? (truncamiento, no es terminal)
        truncado = (not terminado) and self.t >= self.p.max_pasos
        self.estado = s_sig
        return Paso(s_sig, float(sum(comp.values())), terminado, truncado, self.distancia(s_sig), comp)
