"""Prepara la carpeta de datos del sitio (GitHub Pages) a partir de las fuentes del repositorio.

Uso:  python docs/construir_datos.py _site/data

No inventa ni corrige valores: copia los CSV/JSON tal como están y extrae de los informes del
entrenamiento físico (07_validacion/resultados/entrenamiento_fisico/P*/README.md) los registros
seriales PASO, EPISODIO y Q que la operadora capturó en el ESP32. Las líneas con caracteres
corruptos que no se pueden interpretar se descartan y se cuentan en el resumen.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
VAL = RAIZ / "07_validacion"

# Copias directas: destino relativo -> origen relativo a la raíz del repo
COPIAS = {
    "ldr": "07_validacion/datos_crudos/caracterizacion_ldr",
    "qlocal": "07_validacion/resultados/q_learning_local",
}
EXCLUIR = {".npy"}  # el sitio no usa los binarios de NumPy (las tablas Q también están en CSV)

# Pestaña «Código»: archivos que se pueden abrir desde la página, agrupados por carpeta
GRUPOS_CODIGO = [
    ("Parámetros y modelo", ["config/robot_params.json", "04_modelado/MDP.md", "04_modelado/cinematica_experimental.md",
                             "04_modelado/scripts/*.py"]),
    ("Pruebas en el hardware (Arduino)", ["06_firmware/pruebas/*/*.ino", "06_firmware/pruebas/*/README.md",
                                          "07_validacion/datos_crudos/calibracion_servos/*.ino"]),
    ("Análisis de la caracterización", ["07_validacion/analizar_caracterizacion_ldr.py", "07_validacion/generar_comandos_ldr.py",
                                        "07_validacion/registrar_serial.py", "07_validacion/datos_crudos/caracterizacion_ldr/README.md"]),
    ("Q-Learning sobre el mapa caracterizado", ["05_simulacion/entorno_experimental.py", "05_simulacion/q_learning_experimental.py",
                                                "05_simulacion/entrenamiento_local.py", "05_simulacion/validacion_local.py",
                                                "05_simulacion/sensibilidad_hiperparametros.py", "05_simulacion/analisis_convergencia.py"]),
    ("Simulación del modelo de diseño", ["05_simulacion/entorno.py", "05_simulacion/q_learning.py", "05_simulacion/experimentos.py",
                                         "05_simulacion/barrido_hiperparametros.py", "05_simulacion/animacion.py",
                                         "05_simulacion/tests/*.py"]),
    ("Firmware del robot: entrenamiento (8 acciones)", ["06_firmware/BrazoQLearningGlobal/*"]),
    ("Firmware del robot: validación final de las políticas", ["06_firmware/BrazoQLearningFinal/README.md",
                                                              "06_firmware/BrazoQLearningFinal/*.ino",
                                                              "06_firmware/BrazoQLearningFinal/*.h"]),
    ("Firmware del ESP32 (versión de diseño, 4 acciones)", ["06_firmware/BrazoQLearning/*", "06_firmware/platformio.ini",
                                                "06_firmware/test/paridad/*.cpp", "06_firmware/README.md"]),
    ("Mecánica", ["02_mecanica/inventario_cad.md", "02_mecanica/scripts/analizar_stl.py"]),
    ("Electrónica", ["03_electronica/README.md", "03_electronica/calculos_electronica.py", "03_electronica/generar_figuras.py"]),
    ("Informes de las pruebas físicas", ["07_validacion/resultados/entrenamiento_fisico/*/README.md", "07_validacion/resultados/validacion_final/README.md"]),
    ("Este sitio web", ["docs/construir_datos.py", "docs/js/*.js", ".github/workflows/pages.yml"]),
]


def copiar_codigo(destino: Path) -> None:
    grupos = []
    for nombre, patrones in GRUPOS_CODIGO:
        archivos = []
        for pat in patrones:
            for f in sorted(RAIZ.glob(pat)):
                if f.is_file():
                    rel = f.relative_to(RAIZ).as_posix()
                    if rel in archivos:
                        continue
                    t = destino / "codigo" / rel
                    t.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(f, t)
                    archivos.append(rel)
        grupos.append({"grupo": nombre, "archivos": [{"ruta": a, "lineas": (RAIZ / a).read_text(encoding="utf-8", errors="replace").count("\n")}
                                                       for a in archivos]})
    (destino / "codigo.json").write_text(json.dumps(grupos, ensure_ascii=False, indent=1))


def copiar(destino: Path) -> None:
    for d, o in COPIAS.items():
        for f in (RAIZ / o).rglob("*"):
            if f.is_file() and f.suffix not in EXCLUIR:
                t = destino / d / f.relative_to(RAIZ / o)
                t.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, t)
    # Salidas de 07_validacion/analizar_caracterizacion_ldr.py (el flujo de Pages lo ejecuta antes de este script)
    graf, proc = VAL / "graficas" / "caracterizacion_ldr", VAL / "datos_procesados"
    t = destino / "ldr_analisis"
    t.mkdir(parents=True, exist_ok=True)
    indice = {"graficas": [], "csv": []}
    for f in sorted(graf.glob("*.png")) if graf.exists() else []:
        shutil.copy2(f, t / f.name)
        indice["graficas"].append(f.name)
    for f in sorted(proc.glob("*.csv")):
        shutil.copy2(f, t / f.name)
        indice["csv"].append(f.name)
    (t / "indice.json").write_text(json.dumps(indice, ensure_ascii=False, indent=1))
    # Estudios con marca de tiempo: se toma la corrida más reciente de cada uno
    for nombre in ("sensibilidad_hiperparametros", "analisis_convergencia"):
        corridas = sorted(p for p in (VAL / "resultados" / nombre).iterdir() if p.is_dir())
        if not corridas:
            continue
        ult = corridas[-1]
        t = destino / nombre
        t.mkdir(parents=True, exist_ok=True)
        for f in ult.glob("*"):
            if f.is_file():
                shutil.copy2(f, t / f.name)
        (t / "graficas").mkdir(exist_ok=True)
        graf = []
        for g in sorted((ult / "graficas").glob("*.png")):
            shutil.copy2(g, t / "graficas" / g.name)
            graf.append(g.name)
        (t / "indice.json").write_text(json.dumps({"corrida": ult.name, "graficas": graf}, ensure_ascii=False, indent=1))


def num(x: str):
    try:
        return float(x)
    except ValueError:
        return None


def extraer_fisico(readme: Path, objetivo: str) -> dict:
    """Recorre los bloques ```text del informe; cada bloque es un registro serial.
    Solo toma las líneas del objetivo del informe: un registro puede empezar con datos de la sesión anterior."""
    registros, actual, dentro = [], None, False
    for linea in readme.read_text(encoding="utf-8", errors="replace").splitlines():
        if linea.startswith("```text"):
            actual, dentro = [], True
            continue
        if dentro and linea.startswith("```"):
            registros.append(actual)
            dentro = False
            continue
        if dentro:
            actual.append(linea.strip())

    episodios, vistos, q_exportaciones, descartadas, ajenas = [], {}, [], 0, 0
    for r_i, lineas in enumerate(registros, 1):
        pasos, q_actual = [], []
        for ln in lineas:
            c = ln.split(",")
            if c[0] in ("PASO", "EPISODIO", "Q") and len(c) > 1 and c[1] != objetivo:
                ajenas += 1
                continue
            if c[0] == "PASO" and len(c) == 12:
                v = [num(x) for x in c[2:]]
                if None in v:
                    descartadas += 1
                    continue
                ep, paso, acc, b1, b2, adc, dist, rec, term, inv = v
                pasos.append({"paso": int(paso), "accion": int(acc), "b1": b1, "b2": b2, "adc": adc,
                              "dist": dist, "r": rec, "terminal": int(term), "invalida": int(inv)})
            elif c[0] == "EPISODIO" and len(c) == 11:
                v = [num(x) for x in c[2:]]
                if None in v:
                    descartadas += 1
                    pasos = []
                    continue
                ep, entrenar, n, ret, exito, inval, adc_f, dur, interr = v
                e = {"registro": r_i, "episodio": int(ep), "entrenar": int(entrenar), "pasos": int(n),
                     "retorno": ret, "exito": int(exito), "invalidas": int(inval), "adc_final": adc_f,
                     "duracion_s": dur / 1000, "interrumpido": int(interr),
                     "trayectoria": pasos if len(pasos) == int(n) else []}
                clave = ln  # misma línea EPISODIO (incluye la duración en ms) = mismo episodio repetido
                if clave in vistos:
                    previo = episodios[vistos[clave]]
                    if len(e["trayectoria"]) > len(previo["trayectoria"]):
                        episodios[vistos[clave]] = e
                else:
                    vistos[clave] = len(episodios)
                    episodios.append(e)
                pasos = []
            elif c[0] == "Q" and len(c) == 12:
                v = [num(x) for x in c[2:]]
                if None in v:
                    descartadas += 1
                    continue
                q_actual.append(v)
        if q_actual:
            q_exportaciones.append({"registro": r_i, "filas": q_actual})
    q_todas = list(q_exportaciones)

    # Comprobación de la convención de acciones con los propios registros (cambio de consigna por acción)
    deltas: dict[int, dict[str, int]] = {}
    for e in episodios:
        t = e["trayectoria"]
        for a, b in zip(t, t[1:]):
            if b["invalida"]:
                continue
            d = f"{b['b1'] - a['b1']:+.0f},{b['b2'] - a['b2']:+.0f}"
            deltas.setdefault(b["accion"], {}).setdefault(d, 0)
            deltas[b["accion"]][d] += 1
    return {"episodios": episodios, "q_final": q_exportaciones[-1] if q_exportaciones else None,
            "n_exportaciones_q": len(q_exportaciones), "lineas_descartadas": descartadas, "lineas_otro_objetivo": ajenas,
            "deltas_por_accion": {str(k): v for k, v in sorted(deltas.items())}, "_q_todas": q_todas}


def verificar_tabla_q(v: dict) -> None:
    """Comprueba de qué episodios sale la tabla Q final repitiendo, con la regla de Q-Learning del firmware
    (α = 0,1; γ = 0,99; aritmética float32; estado terminal sin término futuro; acción inválida: s' = s),
    las transiciones PASO registradas, y compara el resultado con cada exportación EXPORT (o con tablas_q.h).
    No modifica ningún dato: solo agrega v["verificacion_q"] y v["registros_politica"]."""
    import numpy as np
    alfa, gamma = np.float32(0.1), np.float32(0.99)
    tabla = lambda filas: (lambda q: ([q.__setitem__(((int(f[0]) - 5) // 5, (int(f[1]) - 5) // 5), f[2:]) for f in filas], q)[1])(np.zeros((33, 35, 8), np.float32))
    def repetir(q, eps):
        q = q.copy()
        for e in eps:
            b1, b2 = 90, 90
            for p in e["trayectoria"]:
                i, j, n1, n2 = (b1 - 5) // 5, (b2 - 5) // 5, int(p["b1"]), int(p["b2"])
                fut = np.float32(0) if p["terminal"] else gamma * q[(n1 - 5) // 5, (n2 - 5) // 5].max()
                q[i, j, p["accion"]] = q[i, j, p["accion"]] + alfa * (np.float32(p["r"]) + fut - q[i, j, p["accion"]])
                b1, b2 = n1, n2
        return q
    tr = [e for e in v["episodios"] if e["entrenar"]]
    regs = sorted({e["registro"] for e in tr})
    refs = [(x["registro"], f"exportación EXPORT del registro {x['registro']}", tabla(x["filas"])) for x in v.pop("_q_todas")]
    if not refs and v["q_final"]:
        refs = [(10 ** 6, "tabla de tablas_q.h (firmware de validación final)", tabla(v["q_final"]["filas"]))]
    comp, origen = [], {}
    for k, nombre, qref in refs:
        cand = []
        for d in regs:
            sub = [e for e in tr if d <= e["registro"] <= k]
            if sub and all(e["trayectoria"] for e in sub):
                cand.append((f"tabla en cero + entrenamiento de los registros {d}–{min(k, regs[-1])}", repetir(np.zeros((33, 35, 8), np.float32), sub), {e["registro"] for e in sub}))
        for k0, n0, q0 in refs:
            sub = [e for e in tr if k0 < e["registro"] <= k]
            if k0 < k and sub and all(e["trayectoria"] for e in sub):
                cand.append((f"{n0} + entrenamiento de los registros {min(x['registro'] for x in sub)}–{max(x['registro'] for x in sub)}", repetir(q0, sub),
                             origen.get(k0, {e["registro"] for e in tr if e["registro"] <= k0}) | {e["registro"] for e in sub}))
        for desc, q, usados in cand:
            dif = float(np.abs(q - qref).max())
            comp.append({"referencia": nombre, "reconstruccion": desc, "max_dif": dif, "coincide": dif < 1e-5})
            if dif < 1e-5 and k not in origen:
                origen[k] = usados
        if k not in origen:
            origen[k] = {e["registro"] for e in tr if e["registro"] <= k}
    v["verificacion_q"] = comp
    v["registros_politica"] = sorted(origen[refs[-1][0]]) if refs else regs


def main() -> None:
    destino = Path(sys.argv[1] if len(sys.argv) > 1 else "_site/data")
    destino.mkdir(parents=True, exist_ok=True)
    copiar(destino)
    copiar_codigo(destino)
    fisico = {}
    for d in sorted((VAL / "resultados" / "entrenamiento_fisico").iterdir()):
        if (d / "README.md").exists():
            fisico[d.name] = extraer_fisico(d / "README.md", d.name)
            ep = fisico[d.name]["episodios"]
            print(f"{d.name}: {len(ep)} episodios ({sum(1 for e in ep if e['trayectoria'])} con trayectoria), "
                  f"{fisico[d.name]['n_exportaciones_q']} exportaciones Q, "
                  f"{fisico[d.name]['lineas_descartadas']} líneas descartadas, "
                  f"{fisico[d.name]['lineas_otro_objetivo']} de otro objetivo")
    # Tablas Q que carga el firmware de validación final (06_firmware/BrazoQLearningFinal/tablas_q.h).
    # Si un objetivo no tiene exportación EXPORT en su informe, se usa esta tabla y se marca su origen.
    tq = RAIZ / "06_firmware" / "BrazoQLearningFinal" / "tablas_q.h"
    if tq.exists():
        import re
        vals = [float(x.rstrip("f")) for x in re.findall(r"[-+]?\d\.\d+e[-+]\d+f", tq.read_text())]
        n1, n2, na = 33, 35, 8
        if len(vals) == 3 * n1 * n2 * na:
            for k, nombre in enumerate(("P1", "P2", "P3")):
                base = k * n1 * n2 * na
                filas = [[5 + 5 * i, 5 + 5 * j] + vals[base + (i * n2 + j) * na: base + (i * n2 + j + 1) * na]
                         for i in range(n1) for j in range(n2)]
                if nombre in fisico and fisico[nombre]["q_final"]:
                    # Comparación de la tabla del firmware final con la última exportación del informe
                    ref = {(f[0], f[1]): f[2:] for f in fisico[nombre]["q_final"]["filas"]}
                    fisico[nombre]["tablas_q_h_max_dif"] = max(abs(a - b) for f in filas for a, b in zip(f[2:], ref.get((f[0], f[1]), [0] * na)))
                if nombre in fisico and not fisico[nombre]["q_final"]:
                    fisico[nombre]["q_final"] = {"registro": None, "filas": filas,
                                                 "origen": "reconstruida a partir de las transiciones registradas (tablas_q.h)"}
                    print(f"{nombre}: tabla Q tomada de tablas_q.h (reconstruida)")
    for nombre, v in fisico.items():
        verificar_tabla_q(v)
        print(f"{nombre}: tabla Q final explicada por los registros {v['registros_politica']}; "
              + "; ".join(f"{c['reconstruccion']} vs {c['referencia']}: {c['max_dif']:.1e}" for c in v["verificacion_q"] if c["coincide"]))
    (destino / "fisico.json").write_text(json.dumps(fisico, ensure_ascii=False))


if __name__ == "__main__":
    main()
