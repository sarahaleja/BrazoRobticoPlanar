"""Paridad Python <-> C++: el firmware del ESP32 debe calcular lo mismo que la simulación.

Compila en el PC entorno.cpp y agente.cpp del firmware (sin Arduino) y compara cinemática
directa, transiciones, recompensas, fin del episodio, actualización de Q y decaimiento de ε.
Se omite si no hay compilador g++.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from entorno import EntornoBrazo  # noqa: E402
from q_learning import AgenteQ, epsilon_episodio  # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
FW = RAIZ / "06_firmware"
SECUENCIA = [1, 3, 3, 1, 0, 2, 2, 2, 3, 3, 3, 3, 1, 1, 1, 1] + [3] * 20 + [1]   # igual que paridad.cpp


@pytest.fixture(scope="module")
def salida_cpp(tmp_path_factory):
    if shutil.which("g++") is None:
        pytest.skip("g++ no disponible")
    exe = tmp_path_factory.mktemp("paridad") / "paridad"
    subprocess.run(["g++", "-std=c++17", "-O1", "-I", str(FW / "BrazoQLearning"),
                    str(FW / "test" / "paridad" / "paridad.cpp"),
                    str(FW / "BrazoQLearning" / "entorno.cpp"), str(FW / "BrazoQLearning" / "agente.cpp"),
                    "-o", str(exe)], check=True)
    return json.loads(subprocess.run([str(exe)], capture_output=True, text=True, check=True).stdout)


def test_config_h_sincronizado():
    r = subprocess.run([sys.executable, str(RAIZ / "04_modelado" / "scripts" / "generar_config_h.py"), "--verificar"])
    assert r.returncode == 0, "config.h no coincide con robot_params.json: regenerar"


def test_dimensiones(salida_cpp):
    env = EntornoBrazo()
    assert salida_cpp["n_estados"] == env.n_estados and salida_cpp["n_acciones"] == env.n_acciones
    assert tuple(salida_cpp["s0"]) == env.s0
    assert salida_cpp["bytes_tablas"] == 4 * 1147 * 4 * 4


def test_cinematica_directa(salida_cpp):
    env = EntornoBrazo()
    for i1, i2, x, y in salida_cpp["fk"]:
        assert np.allclose(env.cinematica_directa((i1, i2)), (x, y), atol=1e-3)


def test_transiciones_recompensas_y_actualizacion_de_Q(salida_cpp):
    env = EntornoBrazo()
    for k, filas in salida_cpp["secuencias"].items():
        ag = AgenteQ(env.n_estados, env.n_acciones, 0.3, env.p.gamma, np.random.default_rng(0))
        env.reset(k)
        for (i1, i2, rec, term, trunc, q), a in zip(filas, SECUENCIA):
            s = env.indice_plano(env.estado)
            r = env.step(a)
            ag.actualizar(s, a, r.recompensa, env.indice_plano(r.estado), r.terminado)
            assert r.estado == (i1, i2), k
            assert np.isclose(r.recompensa, rec, atol=1e-3), (k, r.recompensa, rec)
            assert (r.terminado, r.truncado) == (bool(term), bool(trunc))
            assert np.isclose(ag.Q[s, a], q, atol=1e-3)


def test_epsilon(salida_cpp):
    for e, eps in salida_cpp["epsilon"]:
        assert np.isclose(epsilon_episodio(e, 1.0, 0.05, 0.98), eps, atol=1e-5)


def test_guia_del_firmware_sincronizada():
    r = subprocess.run([sys.executable, str(FW / "construir_guia.py"), "--verificar"])
    assert r.returncode == 0, "06_firmware/README.md desactualizado: ejecutar construir_guia.py"
