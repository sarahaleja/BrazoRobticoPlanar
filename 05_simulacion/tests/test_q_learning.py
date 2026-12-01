"""Pruebas de la regla de Q-Learning y de la política epsilon-greedy."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from q_learning import AgenteQ, epsilon_episodio  # noqa: E402


def agente(alpha=0.5, gamma=0.9, seed=0):
    return AgenteQ(3, 2, alpha, gamma, np.random.default_rng(seed))


def test_regla_de_actualizacion_no_terminal():
    ag = agente()
    ag.Q[1] = [2.0, 4.0]
    ag.actualizar(0, 1, r=1.0, s_sig=1, terminal=False)
    # Q = 0 + 0.5 * (1 + 0.9*4 - 0) = 2.3
    assert np.isclose(ag.Q[0, 1], 2.3)


def test_terminal_no_hace_bootstrap():
    ag = agente()
    ag.Q[1] = [100.0, 100.0]
    ag.actualizar(0, 0, r=10.0, s_sig=1, terminal=True)
    assert np.isclose(ag.Q[0, 0], 5.0)


def test_greedy_desempata_al_azar_y_elige_maximo():
    ag = agente()
    ag.Q[0] = [1.0, 1.0]
    elegidas = {ag.accion_greedy(0) for _ in range(50)}
    assert elegidas == {0, 1}
    ag.Q[0] = [0.0, 3.0]
    assert all(ag.accion_greedy(0) == 1 for _ in range(20))


def test_epsilon_cero_siempre_explota_y_uno_explora():
    ag = agente()
    ag.Q[0] = [0.0, 3.0]
    assert all(ag.elegir_accion(0, 0.0) == 1 for _ in range(50))
    assert {ag.elegir_accion(0, 1.0) for _ in range(200)} == {0, 1}


def test_decaimiento_de_epsilon():
    assert epsilon_episodio(0, 1.0, 0.05, 0.98) == 1.0
    assert np.isclose(epsilon_episodio(10, 1.0, 0.05, 0.98), 0.98 ** 10)
    assert epsilon_episodio(1000, 1.0, 0.05, 0.98) == 0.05


def test_reproducible_con_la_misma_semilla():
    a, b = agente(seed=7), agente(seed=7)
    assert [a.elegir_accion(0, 0.5) for _ in range(30)] == [b.elegir_accion(0, 0.5) for _ in range(30)]


def test_experimento_registra_pasos_del_episodio_de_entrenamiento():
    """Los pasos registrados deben ser los del episodio con exploración, no los de la evaluación greedy."""
    from entorno import Parametros
    from experimentos import correr
    cfg = {"alpha": 0.3, "eps0": 1.0, "eps_min": 1.0, "eps_decaimiento": 1.0, "episodios": 5}
    filas = correr("P4", 0, cfg, Parametros.desde_json())
    for f in filas:
        assert 1 <= f["pasos"] <= 150
    # con epsilon = 1 (todo al azar) los episodios no coinciden con la evaluación greedy
    assert any(f["pasos"] != f["greedy_pasos"] for f in filas)
