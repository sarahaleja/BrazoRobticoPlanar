"""Experimentos reproducibles de Q-Learning en el entorno simulado (resultados SIMULADOS).

Uso:
    python3 05_simulacion/experimentos.py --config 05_simulacion/config/base.json

Guarda en 07_validacion/resultados/sim/<exp_id>/:
    episodios.csv   una fila por (semilla, objetivo, episodio) con todas las métricas
    meta.json       parámetros, semillas, commit de git, fecha
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from entorno import EntornoBrazo, Parametros  # noqa: E402
from q_learning import AgenteQ, epsilon_episodio  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]


def evaluar_greedy(env: EntornoBrazo, agente: AgenteQ, objetivo: str):
    """Recorrido sin exploración (epsilon = 0) para medir la política aprendida."""
    s = env.reset(objetivo)
    for t in range(1, env.p.max_pasos + 1):
        r = env.step(agente.accion_greedy(env.indice_plano(s)))
        s = r.estado
        if r.terminado:
            return True, t, r.distancia_mm
    return False, env.p.max_pasos, r.distancia_mm


def correr(objetivo: str, semilla: int, cfg: dict, params: Parametros):
    rng = np.random.default_rng(semilla)
    env = EntornoBrazo(params)
    ag = AgenteQ(env.n_estados, env.n_acciones, cfg["alpha"], params.gamma, rng)
    filas = []
    for k in range(cfg["episodios"]):
        eps = epsilon_episodio(k, cfg["eps0"], cfg["eps_min"], cfg["eps_decaimiento"])
        s = env.reset(objetivo)
        G, n_lim = 0.0, 0
        while True:
            si = env.indice_plano(s)
            a = ag.elegir_accion(si, eps)
            r = env.step(a)
            ag.actualizar(si, a, r.recompensa, env.indice_plano(r.estado), r.terminado)
            G += r.recompensa
            n_lim += r.componentes["limite"] != 0
            s = r.estado
            if r.terminado or r.truncado:
                break
        pasos_ep = env.t                     # antes de evaluar: evaluar_greedy reinicia el entorno
        ok_g, pasos_g, d_g = evaluar_greedy(env, ag, objetivo)
        filas.append({"semilla": semilla, "objetivo": objetivo, "episodio": k + 1,
                      "pasos": pasos_ep, "recompensa_acumulada": round(G, 4), "exito": int(r.terminado),
                      "distancia_final_mm": round(r.distancia_mm, 3), "choques_limite": n_lim,
                      "epsilon": round(eps, 5), "alpha": cfg["alpha"], "gamma": params.gamma,
                      "greedy_exito": int(ok_g), "greedy_pasos": pasos_g,
                      "greedy_distancia_mm": round(d_g, 3)})
    return filas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", type=Path, required=True)
    args = ap.parse_args()
    cfg = json.loads(args.config.read_text(encoding="utf-8"))
    params = Parametros.desde_json()
    out = RAIZ / "07_validacion" / "resultados" / "sim" / cfg["exp_id"]
    out.mkdir(parents=True, exist_ok=True)
    objetivos = cfg.get("objetivos", list(params.objetivos))
    filas = []
    for obj in objetivos:
        for sem in cfg["semillas"]:
            filas += correr(obj, sem, cfg, params)
    with open(out / "episodios.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader(); w.writerows(filas)
    try:
        commit = subprocess.run(["git", "-C", str(RAIZ), "rev-parse", "--short", "HEAD"],
                                capture_output=True, text=True).stdout.strip()
    except OSError:
        commit = "desconocido"
    meta = {"tipo": "SIMULADO", "exp_id": cfg["exp_id"], "config": cfg, "commit": commit,
            "fecha_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "parametros_entorno": params.__dict__}
    (out / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    print(f"{len(filas)} filas -> {out.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
