"""Pruebas de consistencia geométrica (no implementan aprendizaje)."""
import importlib.util
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "va", RAIZ / "04_modelado" / "scripts" / "verificar_alcanzabilidad.py")
va = importlib.util.module_from_spec(spec)
spec.loader.exec_module(va)


def test_numero_de_estados_coincide_con_documento_preliminar():
    par = va.cargar_parametros()
    assert va.analizar(par)["n_estados"] == 1147  # 37 x 31


def test_cinematica_directa_casos_analiticos():
    assert np.allclose(va.cinematica_directa(0, 0, 100, 100), (200, 0))
    assert np.allclose(va.cinematica_directa(90, 0, 100, 100), (0, 200), atol=1e-9)
    assert np.allclose(va.cinematica_directa(90, 90, 100, 100), (-100, 100), atol=1e-9)


def test_jacobiano_coincide_con_diferencias_finitas():
    q, h = (40.0, 70.0), 1e-4
    J = va.jacobiano(*q, 100, 100)
    for j in range(2):
        dq = [0.0, 0.0]; dq[j] = h
        p1 = np.array(va.cinematica_directa(q[0] + dq[0], q[1] + dq[1], 100, 100))
        p0 = np.array(va.cinematica_directa(q[0] - dq[0], q[1] - dq[1], 100, 100))
        assert np.allclose((p1 - p0) / np.deg2rad(2 * h), J[:, j], rtol=1e-5)


def test_objetivos_alcanzables_en_el_continuo():
    res = va.analizar(va.cargar_parametros())
    for k, o in res["objetivos"].items():
        assert o["dmin_continuo_mm"] < 0.5, k
