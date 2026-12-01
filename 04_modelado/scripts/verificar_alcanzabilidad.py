"""Verificación de alcanzabilidad (Cálculos 04-07, versión preliminar).

Usa EXCLUSIVAMENTE cinemática directa sobre mallas de ángulos. El barrido es una
herramienta de análisis del espacio de estados; no genera acciones ni políticas
(la cinemática inversa está prohibida por el enunciado).

Supuesto abierto (D-05): q2 se mide relativo al eslabón 1 (q2 = 0 -> extendido).

Uso:  python3 04_modelado/scripts/verificar_alcanzabilidad.py [--json salida.json]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[2]


def cargar_parametros(ruta: Path = RAIZ / "config" / "robot_params.json") -> dict:
    p = json.loads(ruta.read_text(encoding="utf-8"))
    g, a, m = p["geometria"], p["articulaciones"], p["mdp_preliminar"]
    return {
        "L1": g["L1_mm"]["valor"],
        "L2": g["L2_mm"]["valor"],
        "q1": a["q1_rango_deg"]["valor"],
        "q2": a["q2_rango_deg"]["valor"],
        "q0": a["q_inicial_deg"]["valor"],
        "dq": m["delta_q_deg"],
        "objetivos": {k: v for k, v in p["objetivos_mm"].items() if k.startswith("P")},
    }


def cinematica_directa(q1_deg, q2_deg, L1, L2):
    """p = [L1 cos q1 + L2 cos(q1+q2), L1 sin q1 + L2 sin(q1+q2)]  [mm]."""
    q1, q2 = np.deg2rad(q1_deg), np.deg2rad(q2_deg)
    return (L1 * np.cos(q1) + L2 * np.cos(q1 + q2),
            L1 * np.sin(q1) + L2 * np.sin(q1 + q2))


def jacobiano(q1_deg, q2_deg, L1, L2):
    """Derivada de la cinemática directa respecto a q [mm/rad] (sensibilidad, Cálculo 07)."""
    q1, q2 = np.deg2rad(q1_deg), np.deg2rad(q2_deg)
    s1, c1, s12, c12 = np.sin(q1), np.cos(q1), np.sin(q1 + q2), np.cos(q1 + q2)
    return np.array([[-L1 * s1 - L2 * s12, -L2 * s12],
                     [L1 * c1 + L2 * c12, L2 * c12]])


def analizar(par: dict, tolerancias=(2.0, 3.5, 5.0, 10.0)) -> dict:
    L1, L2, dq = par["L1"], par["L2"], par["dq"]
    g1 = np.arange(par["q1"][0], par["q1"][1] + 1e-9, dq)
    g2 = np.arange(par["q2"][0], par["q2"][1] + 1e-9, dq)
    Q1, Q2 = np.meshgrid(g1, g2, indexing="ij")
    X, Y = cinematica_directa(Q1, Q2, L1, L2)
    f1 = np.arange(par["q1"][0], par["q1"][1] + 1e-9, 0.1)
    f2 = np.arange(par["q2"][0], par["q2"][1] + 1e-9, 0.1)
    F1, F2 = np.meshgrid(f1, f2, indexing="ij")
    XF, YF = cinematica_directa(F1, F2, L1, L2)
    x0, y0 = cinematica_directa(*par["q0"], L1, L2)
    out = {
        "n_q1": int(len(g1)), "n_q2": int(len(g2)), "n_estados": int(Q1.size),
        "p_inicial_mm": [round(float(x0), 2), round(float(y0), 2)],
        "objetivos": {},
    }
    for k, (tx, ty) in par["objetivos"].items():
        d = np.hypot(X - tx, Y - ty)
        i = np.unravel_index(d.argmin(), d.shape)
        qa, qb = float(g1[i[0]]), float(g2[i[1]])
        J = jacobiano(qa, qb, L1, L2)
        paso = np.deg2rad(dq)
        out["objetivos"][k] = {
            "r_mm": round(float(np.hypot(tx, ty)), 2),
            "dmin_discreto_mm": round(float(d.min()), 3),
            "q_mas_cercano_deg": [qa, qb],
            "dmin_continuo_mm": round(float(np.hypot(XF - tx, YF - ty).min()), 3),
            "estados_dentro_tol": {str(t): int((d <= t).sum()) for t in tolerancias},
            "desplazamiento_por_paso_mm": {
                "dq1": round(float(np.linalg.norm(J[:, 0]) * paso), 2),
                "dq2": round(float(np.linalg.norm(J[:, 1]) * paso), 2),
            },
        }
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", type=Path)
    res = analizar(cargar_parametros())
    args = ap.parse_args()
    texto = json.dumps(res, indent=2, ensure_ascii=False)
    print(texto)
    if args.json:
        args.json.write_text(texto, encoding="utf-8")


if __name__ == "__main__":
    main()
