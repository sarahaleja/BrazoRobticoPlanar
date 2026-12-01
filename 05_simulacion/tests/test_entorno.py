"""Pruebas del entorno (sin agente): transiciones, límites, recompensas, terminales."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from entorno import EntornoBrazo, Parametros  # noqa: E402


@pytest.fixture
def env():
    return EntornoBrazo()


def estado_meta(env, k):
    """Estado meta por barrido de cinemática directa (análisis, no control)."""
    metas = [(i1, i2) for i1 in range(env.N1) for i2 in range(env.N2) if env.es_meta((i1, i2), k)]
    assert len(metas) == 1, (k, metas)
    return metas[0]


def test_dimensiones_e_indexacion(env):
    assert (env.N1, env.N2, env.n_estados, env.n_acciones) == (37, 31, 1147, 4)
    assert env.s0 == (18, 30)                       # q = (90°, 150°)
    assert env.indice_plano((36, 30)) == 1146       # último estado
    assert np.allclose(env.cinematica_directa(env.s0), (-50.0, 13.397), atol=1e-3)


def test_transiciones_deterministas(env):
    env.reset("P1")
    assert env.step(0).estado == (19, 30)   # q1 +5
    assert env.step(1).estado == (18, 30)   # q1 -5
    assert env.step(3).estado == (18, 29)   # q2 -5
    assert env.step(2).estado == (18, 30)   # q2 +5


def test_limite_articular_no_mueve_y_penaliza(env):
    env.reset("P1")                          # q2 = 150°, ya en el máximo
    r = env.step(2)
    assert r.estado == (18, 30)
    assert r.componentes["limite"] == env.p.r_limite
    assert not r.terminado


def test_un_estado_meta_por_objetivo_con_tolerancia_5mm(env):
    esperado = {"P1": (105, 60), "P2": (65, 50), "P3": (15, 60), "P4": (30, 120)}
    for k, q in esperado.items():
        assert env.angulos(estado_meta(env, k)) == q


def test_aproximacion_es_de_potencial(env):
    """Suma descontada de F = gamma^T Phi(s_T) - Phi(s_0) en una trayectoria cualquiera."""
    rng = np.random.default_rng(0)
    env.reset("P2")
    phi0, suma, g = env.potencial(env.s0), 0.0, 1.0
    for _ in range(60):
        r = env.step(int(rng.integers(4)))
        suma += g * r.componentes["aproximacion"]
        g *= env.p.gamma
        if r.terminado or r.truncado:
            break
    phiT = env.potencial(r.estado, r.terminado)
    assert np.isclose(suma, g * phiT - phi0)


def test_camino_mas_corto_tiene_retorno_positivo_y_termina(env):
    for k in env.p.objetivos:
        meta = estado_meta(env, k)
        env.reset(k)
        acciones = ([0 if meta[0] > env.s0[0] else 1] * abs(meta[0] - env.s0[0])
                    + [2 if meta[1] > env.s0[1] else 3] * abs(meta[1] - env.s0[1]))
        G = 0.0
        for t, a in enumerate(acciones):
            r = env.step(a)
            G += env.p.gamma ** t * r.recompensa
        assert r.terminado and r.componentes["meta"] == env.p.r_meta
        assert G > 0, (k, G)


def test_truncamiento_no_es_terminal(env):
    env.reset("P3")
    for _ in range(env.p.max_pasos):
        r = env.step(2)                      # empuja siempre contra el límite del codo
    assert r.truncado and not r.terminado


def test_sin_cinematica_inversa_en_el_entorno():
    fuente = (Path(__file__).resolve().parents[1] / "entorno.py").read_text(encoding="utf-8")
    for prohibido in ("arccos", "acos(", "atan2", "arctan2"):
        assert prohibido not in fuente


def test_parametros_se_leen_de_la_fuente_unica():
    p = Parametros.desde_json()
    assert p.tolerancia >= 3.5               # mínimo para que P1/P3 sean alcanzables en la malla
    assert p.r_meta > 0 and p.r_paso < 0 and p.r_limite < 0
    assert p.max_pasos >= 33                 # el camino mínimo más largo (P3) cabe en un episodio
