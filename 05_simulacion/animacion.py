"""Animación del aprendizaje (resultado SIMULADO).

Entrena al agente con la misma configuración del experimento base (una semilla) y graba el
brazo, dibujado con cinemática directa, en varios momentos del aprendizaje: episodios de
entrenamiento con exploración y, al final, la política aprendida sin exploración.

Uso:
    python3 05_simulacion/animacion.py                 # los 4 objetivos
    python3 05_simulacion/animacion.py --objetivo P2 --gif

Salida: 07_validacion/graficas/animacion_<objetivo>.mp4 (y .gif con --gif)
Con --json RUTA no graba video: guarda las trayectorias en JSON (las usa el sitio web, docs/).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.animation import FFMpegWriter, FuncAnimation, PillowWriter  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from entorno import EntornoBrazo  # noqa: E402
from q_learning import AgenteQ, epsilon_episodio  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
AZUL, NARANJA, TEXTO, TENUE, VERDE = "#257de0", "#f47230", "#191919", "#666666", "#008a17"
EPISODIOS_A_MOSTRAR = [1, 20, 40, 100]


def entrenar_y_grabar(objetivo, cfg, semilla):
    env = EntornoBrazo()
    rng = np.random.default_rng(semilla)
    ag = AgenteQ(env.n_estados, env.n_acciones, cfg["alpha"], env.p.gamma, rng)
    grabados = []
    for k in range(max(EPISODIOS_A_MOSTRAR)):
        eps = epsilon_episodio(k, cfg["eps0"], cfg["eps_min"], cfg["eps_decaimiento"])
        s = env.reset(objetivo)
        tray, G = [env.angulos(s)], 0.0
        while True:
            si = env.indice_plano(s)
            a = ag.elegir_accion(si, eps)
            r = env.step(a)
            ag.actualizar(si, a, r.recompensa, env.indice_plano(r.estado), r.terminado)
            s, G = r.estado, G + r.recompensa
            tray.append(env.angulos(s))
            if r.terminado or r.truncado:
                break
        if k + 1 in EPISODIOS_A_MOSTRAR:
            grabados.append(dict(titulo=f"Episodio {k + 1} (entrenamiento, ε = {eps:.2f})",
                                 tray=tray, G=G, llego=r.terminado))
    # política aprendida, sin exploración
    s = env.reset(objetivo)
    tray, G = [env.angulos(s)], 0.0
    for _ in range(env.p.max_pasos):
        r = env.step(ag.accion_greedy(env.indice_plano(s)))
        s, G = r.estado, G + r.recompensa
        tray.append(env.angulos(s))
        if r.terminado:
            break
    grabados.append(dict(titulo=f"Política aprendida tras {max(EPISODIOS_A_MOSTRAR)} episodios (ε = 0)",
                         tray=tray, G=G, llego=r.terminado))
    return env, grabados


def animar(objetivo, cfg, semilla, gif=False, fps=15):
    env, grabados = entrenar_y_grabar(objetivo, cfg, semilla)
    L1, L2 = env.p.L1, env.p.L2
    tx, ty = env.p.objetivos[objetivo]

    # una lista plana de cuadros: (índice de episodio grabado, paso), con pausa al final de cada uno
    cuadros = []
    for gi, g in enumerate(grabados):
        cuadros += [(gi, t) for t in range(len(g["tray"]))] + [(gi, len(g["tray"]) - 1)] * fps

    fig, ax = plt.subplots(figsize=(7.2, 6.6))
    fig.subplots_adjust(left=0.02, right=0.98, bottom=0.10, top=0.86)
    ax.set_aspect("equal")
    ax.set_xlim(-165, 165); ax.set_ylim(-55, 225); ax.axis("off")
    ax.add_patch(plt.Rectangle((-160, -50), 320, 270, fill=False, ec="#b3b3b3", lw=1))      # tablero
    ax.add_patch(plt.Rectangle((-35, -42), 70, 70, fc="#efefef", ec="#b3b3b3", lw=1))        # base (v2)
    ax.add_patch(plt.Circle((0, 0), L1 + L2, fill=False, ec="#e6e6e6", lw=1, ls="--"))       # alcance
    for k, (px, py) in env.p.objetivos.items():
        activo = k == objetivo
        ax.add_patch(plt.Circle((px, py), 8.1, fill=False, ec=NARANJA if activo else "#cccccc", lw=1.5))
        ax.text(px, py + 12, k, ha="center", fontsize=10, color=TEXTO if activo else "#aaaaaa",
                fontweight="bold" if activo else "normal")
    ax.add_patch(plt.Circle((tx, ty), env.p.tolerancia, color=NARANJA, alpha=0.35, lw=0))   # tolerancia

    estela, = ax.plot([], [], color=AZUL, alpha=0.35, lw=1.2)
    brazo, = ax.plot([], [], "-o", color=AZUL, lw=5, ms=7, mfc="white", mec=AZUL, solid_capstyle="round")
    titulo = fig.text(0.04, 0.93, "", fontsize=13, fontweight="bold", color=TEXTO)
    sub = fig.text(0.04, 0.885, "", fontsize=10, color=TENUE)
    pie = fig.text(0.04, 0.03, (f"SIMULADO · objetivo {objetivo} ({tx}, {ty}) mm · semilla {semilla} · α = {cfg['alpha']}, "
                                f"γ = {env.p.gamma} · brazo dibujado por cinemática directa"), fontsize=8, color=TENUE)
    estado = fig.text(0.04, 0.065, "", fontsize=10, color=TEXTO)

    def fk(q1, q2):
        a, b = np.deg2rad(q1), np.deg2rad(q1 + q2)
        return (L1 * np.cos(a), L1 * np.sin(a)), (L1 * np.cos(a) + L2 * np.cos(b), L1 * np.sin(a) + L2 * np.sin(b))

    def dibujar(c):
        gi, t = cuadros[c]
        g = grabados[gi]
        q1, q2 = g["tray"][t]
        codo, punta = fk(q1, q2)
        brazo.set_data([0, codo[0], punta[0]], [0, codo[1], punta[1]])
        puntas = [fk(*q)[1] for q in g["tray"][: t + 1]]
        estela.set_data([p[0] for p in puntas], [p[1] for p in puntas])
        titulo.set_text(g["titulo"])
        fin = t == len(g["tray"]) - 1
        res = ("llegó al objetivo" if g["llego"] else "agotó los 150 movimientos") if fin else ""
        sub.set_text(f"Movimiento {t} de {len(g['tray']) - 1}" + (f" · {res} · recompensa acumulada {g['G']:+.1f}" if fin else ""))
        estado.set_text(f"q1 = {q1:.0f}°   q2 = {q2:.0f}°   distancia al objetivo = {np.hypot(punta[0]-tx, punta[1]-ty):.1f} mm")
        estado.set_color(VERDE if fin and g["llego"] else TEXTO)
        return brazo, estela, titulo, sub, estado

    anim = FuncAnimation(fig, dibujar, frames=len(cuadros), interval=1000 / fps, blit=False)
    out = RAIZ / "07_validacion" / "graficas"
    out.mkdir(parents=True, exist_ok=True)
    mp4 = out / f"animacion_{objetivo}.mp4"
    anim.save(mp4, writer=FFMpegWriter(fps=fps, bitrate=900), dpi=110)
    if gif:
        anim.save(out / f"animacion_{objetivo}.gif", writer=PillowWriter(fps=fps), dpi=70)
    plt.close(fig)
    resumen = [{"episodio": g["titulo"], "movimientos": len(g["tray"]) - 1, "llego": g["llego"],
                "recompensa": round(g["G"], 1)} for g in grabados]
    print(objetivo, json.dumps(resumen, ensure_ascii=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--objetivo", choices=["P1", "P2", "P3", "P4"])
    ap.add_argument("--semilla", type=int, default=0)
    ap.add_argument("--gif", action="store_true")
    ap.add_argument("--json", type=Path, help="exportar trayectorias (ángulos por paso) en lugar de video")
    a = ap.parse_args()
    cfg = json.loads((RAIZ / "05_simulacion" / "config" / "base.json").read_text(encoding="utf-8"))
    if a.json:
        salida = {"tipo": "SIMULADO", "semilla": a.semilla, "config": cfg["exp_id"], "objetivos": {}}
        for obj in ([a.objetivo] if a.objetivo else ["P1", "P2", "P3", "P4"]):
            _, grabados = entrenar_y_grabar(obj, cfg, a.semilla)
            salida["objetivos"][obj] = [dict(titulo=g["titulo"], llego=bool(g["llego"]), G=round(float(g["G"]), 2),
                                             tray=[[int(q1), int(q2)] for q1, q2 in g["tray"]]) for g in grabados]
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(salida, ensure_ascii=False), encoding="utf-8")
        sys.exit(0)
    for obj in ([a.objetivo] if a.objetivo else ["P1", "P2", "P3", "P4"]):
        animar(obj, cfg, a.semilla, gif=a.gif)
