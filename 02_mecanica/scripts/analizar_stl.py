"""Análisis geométrico de mallas STL binarias (solo lectura de los originales).

Para cada pieza reporta: encabezado, número de triángulos, caja envolvente, volumen
(teorema de la divergencia) y, en planos z dados, los contornos de la sección con
ajuste de circunferencia por mínimos cuadrados (perforaciones).

Uso: python3 02_mecanica/scripts/analizar_stl.py 02_mecanica/stl/*.stl [--json salida.json]
"""
from __future__ import annotations

import argparse
import collections
import json
import struct
from pathlib import Path

import numpy as np


def cargar_stl(ruta: Path):
    b = ruta.read_bytes()
    n = struct.unpack("<I", b[80:84])[0]
    dt = np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")])
    tri = np.frombuffer(b[84:84 + 50 * n], dtype=dt)["v"].reshape(-1, 3, 3).astype(float)
    return b[:80].rstrip(b"\0 ").decode("latin1"), tri


def volumen_mm3(tri) -> float:
    return abs(np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum()) / 6.0


def seccion(tri, z):
    """Contornos cerrados de la intersección de la malla con el plano z."""
    segs = []
    for t in tri:
        d = t[:, 2] - z
        pts = [t[i] + d[i] / (d[i] - d[(i + 1) % 3]) * (t[(i + 1) % 3] - t[i])
               for i in range(3) if (d[i] < 0) != (d[(i + 1) % 3] < 0)]
        if len(pts) == 2:
            segs.append((pts[0][:2], pts[1][:2]))
    k = lambda p: (round(float(p[0]), 3), round(float(p[1]), 3))
    ady = collections.defaultdict(list)
    for a, c in segs:
        ady[k(a)].append(k(c)); ady[k(c)].append(k(a))
    vistos, lazos = set(), []
    for s in ady:
        if s in vistos:
            continue
        lazo, cur = [s], s
        vistos.add(s)
        while (sig := [q for q in ady[cur] if q not in vistos]):
            cur = sig[0]; vistos.add(cur); lazo.append(cur)
        lazos.append(np.array(lazo))
    return lazos


def ajustar_circulo(P):
    A = np.c_[2 * P, np.ones(len(P))]
    c = np.linalg.lstsq(A, (P ** 2).sum(1), rcond=None)[0]
    r = float(np.sqrt(c[2] + c[0] ** 2 + c[1] ** 2))
    res = float(np.abs(np.hypot(*(P - c[:2]).T) - r).max())
    return c[:2], r, res


def analizar(ruta: Path) -> dict:
    enc, tri = cargar_stl(ruta)
    V = tri.reshape(-1, 3)
    mn, mx = V.min(0), V.max(0)
    planos = sorted({float(mn[2] + 0.3), float((mn[2] + mx[2]) / 2), float(mx[2] - 0.3)})
    sec = {}
    for z in planos:
        items = []
        for P in seccion(tri, z):
            if len(P) < 3:
                continue
            a, b = P.min(0), P.max(0)
            item = {"bbox_mm": [round(float(x), 2) for x in (*a, *b)]}
            if len(P) >= 8:
                c, r, res = ajustar_circulo(P)
                if res < 0.15 * r and r < 20:
                    item["circulo"] = {"cx": round(float(c[0]), 2), "cy": round(float(c[1]), 2),
                                       "diam": round(2 * r, 2)}
            items.append(item)
        sec[f"{z:.2f}"] = items
    return {"archivo": ruta.name, "encabezado": enc, "triangulos": int(len(tri)),
            "bbox_min_mm": np.round(mn, 2).tolist(), "bbox_max_mm": np.round(mx, 2).tolist(),
            "dimensiones_mm": np.round(mx - mn, 2).tolist(),
            "volumen_cm3": round(volumen_mm3(tri) / 1000, 2), "secciones": sec}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stl", nargs="+", type=Path)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    res = [analizar(p) for p in a.stl]
    txt = json.dumps(res, indent=1, ensure_ascii=False)
    if a.json:
        a.json.write_text(txt, encoding="utf-8")
    for r in res:
        print(r["archivo"], r["dimensiones_mm"], f'{r["volumen_cm3"]} cm3')
