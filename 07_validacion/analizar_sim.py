"""Curvas de aprendizaje de un experimento SIMULADO (exigidas por la rúbrica).

Lee el CSV crudo sin modificarlo y genera, por objetivo (pequeños múltiplos con la misma escala):
  - recompensa acumulada por episodio: media de las semillas + banda percentil 10-90
  - movimientos por episodio, con el mínimo teórico como referencia

Uso: python3 07_validacion/analizar_sim.py 07_validacion/resultados/sim/<exp_id>
Salida: 07_validacion/graficas/<exp_id>_recompensa.png y _pasos.png, y resumen.csv junto al CSV.
"""
from __future__ import annotations

import json
import sys
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
AZUL, AZUL_BANDA, TEXTO, TENUE, GRID = "#257de0", "#b6d5f8", "#191919", "#666666", "#e6e6e6"
PASOS_MIN = {"P1": 21, "P2": 25, "P3": 33, "P4": 18}          # 04_modelado/MDP.md §6
RETORNO_MIN = {"P1": 99.9, "P2": 104.1, "P3": 105.8, "P4": 97.0}  # camino más corto, sin descuento


def estilo(ax):
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#b3b3b3")
    ax.tick_params(colors=TENUE, labelsize=9)


def figura(d, columna, ylabel, ref, ref_txt, titulo, pie, salida, ylim=None, etiqueta_abajo=False):
    fig, axs = plt.subplots(2, 2, figsize=(10, 6.6), sharex=True, sharey=True)
    for ax, obj in zip(axs.flat, ["P1", "P2", "P3", "P4"]):
        g = d[d.objetivo == obj].groupby("episodio")[columna]
        m, lo, hi = g.mean(), g.quantile(0.10), g.quantile(0.90)
        ax.fill_between(m.index, lo, hi, color=AZUL_BANDA, alpha=0.6, lw=0)
        ax.plot(m.index, m.values, color=AZUL, lw=2)
        ax.axhline(ref[obj], color=TENUE, lw=1, ls=(0, (4, 3)))
        ax.text(m.index.max(), ref[obj], f" {ref_txt} {ref[obj]:g}", color=TENUE, fontsize=8.5,
                va="top" if etiqueta_abajo else "bottom", ha="right")
        ax.set_title(f"{obj}", loc="left", fontsize=11, color=TEXTO, fontweight="bold")
        estilo(ax)
        if ylim:
            ax.set_ylim(*ylim)
    for ax in axs[1]:
        ax.set_xlabel("Episodio", color=TENUE, fontsize=9.5)
    for ax in axs[:, 0]:
        ax.set_ylabel(ylabel, color=TENUE, fontsize=9.5)
    fig.suptitle(titulo, x=0.06, ha="left", fontsize=13, color=TEXTO, fontweight="bold")
    fig.text(0.06, 0.005, "\n".join(textwrap.wrap(pie, 150)), fontsize=8, color=TENUE, ha="left", va="bottom")
    fig.tight_layout(rect=(0, 0.07, 1, 0.97))
    fig.savefig(salida, dpi=200)
    plt.close(fig)


def main(carpeta: Path):
    d = pd.read_csv(carpeta / "episodios.csv")
    meta = json.loads((carpeta / "meta.json").read_text(encoding="utf-8"))
    c = meta["config"]
    n_sem = d.semilla.nunique()
    cond = (f"SIMULADO · {n_sem} semillas por objetivo · α = {c['alpha']}, γ = {d.gamma.iloc[0]}, "
            f"ε = {c['eps0']}·{c['eps_decaimiento']}^k (mín. {c['eps_min']}) · línea: media, banda: percentiles 10–90 · "
            f"fuente: {carpeta.relative_to(RAIZ)}/episodios.csv (commit {meta['commit']})")
    out = RAIZ / "07_validacion" / "graficas"
    out.mkdir(parents=True, exist_ok=True)
    exp = c["exp_id"]
    figura(d, "recompensa_acumulada", "Recompensa acumulada por episodio", RETORNO_MIN, "camino más corto:",
           "El agente aprende a llegar a los cuatro objetivos en 20 a 40 episodios", cond,
           out / f"{exp}_recompensa.png", ylim=(-200, 140))
    figura(d, "pasos", "Movimientos por episodio", PASOS_MIN, "mínimo:",
           "Los episodios bajan de 150 movimientos a cerca del mínimo", cond, out / f"{exp}_pasos.png",
           ylim=(0, 155), etiqueta_abajo=True)
    filas = []
    for (obj, sem), g in d.groupby(["objetivo", "semilla"]):
        ok = (g.sort_values("episodio").greedy_exito == 1).values
        conv = next((i + 1 for i in range(len(ok)) if ok[i:].all()), None)
        ult = g.sort_values("episodio").tail(50)
        filas.append(dict(objetivo=obj, semilla=sem, episodio_converge=conv,
                          exito_ultimos50=ult.exito.mean(), pasos_ultimos50=ult.pasos.mean(),
                          pasos_greedy_final=int(g.sort_values("episodio").greedy_pasos.iloc[-1]),
                          pasos_minimos=PASOS_MIN[obj]))
    r = pd.DataFrame(filas)
    r.to_csv(carpeta / "resumen.csv", index=False)
    print(r.groupby("objetivo")[["episodio_converge", "exito_ultimos50", "pasos_ultimos50",
                                 "pasos_greedy_final", "pasos_minimos"]].median().to_string())


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
