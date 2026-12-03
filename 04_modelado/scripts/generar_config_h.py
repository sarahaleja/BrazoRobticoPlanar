"""Genera 06_firmware/BrazoQLearning/config.h desde la fuente única config/robot_params.json.

Así el firmware (C++) y la simulación (Python) usan exactamente los mismos valores.
Uso: python3 04_modelado/scripts/generar_config_h.py [--verificar]
  --verificar: no escribe; falla (código 1) si config.h no coincide con robot_params.json.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
FUENTE = RAIZ / "config" / "robot_params.json"
DESTINO = RAIZ / "06_firmware" / "BrazoQLearning" / "config.h"


def v(d):
    return d["valor"]


def generar() -> str:
    texto = FUENTE.read_text(encoding="utf-8")
    p = json.loads(texto)
    g, a, m, e, h = p["geometria"], p["articulaciones"], p["mdp_preliminar"], p["entorno"], p["hardware"]
    obj = {k: val for k, val in p["objetivos_mm"].items() if k.startswith("P")}
    acc = v(e["acciones"])
    modo = {"FK": 0, "LDR": 1, "LDR_Y_FK": 2}[v(h["modo_exito"])]
    huella = hashlib.sha256(texto.encode("utf-8")).hexdigest()[:12]
    L = [
        "// =====================================================================",
        "// config.h — GENERADO AUTOMÁTICAMENTE. NO EDITAR A MANO.",
        "// Fuente: config/robot_params.json  (huella sha256 " + huella + ")",
        "// Regenerar: python3 04_modelado/scripts/generar_config_h.py",
        "// =====================================================================",
        "#pragma once",
        "",
        "// ---- Geometría [mm] -------------------------------------------------",
        f"constexpr float L1_MM = {float(v(g['L1_mm']))}f;",
        f"constexpr float L2_MM = {float(v(g['L2_mm']))}f;",
        "",
        "// ---- Articulaciones y discretización [grados] ------------------------",
        f"constexpr int DQ_DEG = {int(m['delta_q_deg'])};",
        f"constexpr int Q1_MIN = {v(a['q1_rango_deg'])[0]};",
        f"constexpr int Q1_MAX = {v(a['q1_rango_deg'])[1]};",
        f"constexpr int Q2_MIN = {v(a['q2_rango_deg'])[0]};",
        f"constexpr int Q2_MAX = {v(a['q2_rango_deg'])[1]};",
        f"constexpr int Q1_INICIAL = {v(a['q_inicial_deg'])[0]};",
        f"constexpr int Q2_INICIAL = {v(a['q_inicial_deg'])[1]};",
        "constexpr int N1 = (Q1_MAX - Q1_MIN) / DQ_DEG + 1;   // 37",
        "constexpr int N2 = (Q2_MAX - Q2_MIN) / DQ_DEG + 1;   // 31",
        "constexpr int N_ESTADOS = N1 * N2;                    // 1147",
        "",
        "// ---- Acciones: {articulación (0 = hombro, 1 = codo), delta en grados} -",
        f"constexpr int N_ACCIONES = {len(acc)};",
        "constexpr int ACCION_EJE[N_ACCIONES]   = {" + ", ".join("0" if x[0] == "q1" else "1" for x in acc) + "};",
        "constexpr int ACCION_DELTA[N_ACCIONES] = {" + ", ".join(str(int(x[1])) for x in acc) + "};",
        "",
        "// ---- Objetivos [mm], origen en el eje del hombro ----------------------",
        f"constexpr int N_OBJETIVOS = {len(obj)};",
        "constexpr const char* OBJETIVO_NOMBRE[N_OBJETIVOS] = {" + ", ".join(f'"{k}"' for k in obj) + "};",
        "constexpr float OBJETIVO_X[N_OBJETIVOS] = {" + ", ".join(f"{float(x)}f" for x, _ in obj.values()) + "};",
        "constexpr float OBJETIVO_Y[N_OBJETIVOS] = {" + ", ".join(f"{float(y)}f" for _, y in obj.values()) + "};",
        "",
        "// ---- MDP y recompensas -----------------------------------------------",
        f"constexpr float GAMMA = {float(m['gamma'])}f;",
        f"constexpr float ALPHA = {float(m['alpha'])}f;",
        f"constexpr int MAX_PASOS = {int(m['max_pasos_episodio'])};",
        f"constexpr float TOLERANCIA_MM = {float(v(e['tolerancia_exito_mm']))}f;",
        f"constexpr float R_PASO = {float(v(e['recompensa_paso']))}f;",
        f"constexpr float R_META = {float(v(e['recompensa_meta']))}f;",
        f"constexpr float R_LIMITE = {float(v(e['penalizacion_limite']))}f;",
        f"constexpr float ESCALA_PHI_MM = {float(v(e['escala_potencial_mm']))}f;",
        f"constexpr bool USAR_APROXIMACION = {'true' if v(e['usar_aproximacion']) else 'false'};",
        "",
        "// ---- Exploración epsilon-greedy (05_simulacion/config/base.json) -------",
    ]
    base = json.loads((RAIZ / "05_simulacion" / "config" / "base.json").read_text(encoding="utf-8"))
    L += [
        f"constexpr float EPS0 = {float(base['eps0'])}f;",
        f"constexpr float EPS_MIN = {float(base['eps_min'])}f;",
        f"constexpr float EPS_DECAIMIENTO = {float(base['eps_decaimiento'])}f;",
        "",
        "// ---- Hardware (03_electronica/README.md) ------------------------------",
        f"constexpr int PIN_SERVO_HOMBRO = {v(h['pin_servo_hombro'])};",
        f"constexpr int PIN_SERVO_CODO = {v(h['pin_servo_codo'])};",
        f"constexpr int PIN_LDR = {v(h['pin_ldr'])};",
        f"constexpr int PIN_LED_BOTON = {v(h['pin_led_boton'])};",
        "// Calibración de los servos (D-14): pulso [us] para 0°, 90° y 180° del servo; lineal por tramos",
        "constexpr int PULSOS_HOMBRO_US[3] = {" + ", ".join(str(int(x)) for x in v(h['servo_hombro_pulsos_us'])) + "};",
        "constexpr int PULSOS_CODO_US[3] = {" + ", ".join(str(int(x)) for x in v(h['servo_codo_pulsos_us'])) + "};",
        f"constexpr int OFFSET_HOMBRO_DEG = {v(h['offset_hombro_deg'])};",
        f"constexpr int OFFSET_CODO_DEG = {v(h['offset_codo_deg'])};",
        f"constexpr bool INVERTIR_CODO = {'true' if v(h['invertir_codo']) else 'false'};",
        f"constexpr int TIEMPO_ASENTAMIENTO_MS = {v(h['tiempo_asentamiento_ms'])};",
        f"constexpr int LDR_MUESTRAS = {v(h['ldr_muestras'])};",
        f"constexpr int LDR_ESPERA_LED_MS = {v(h['ldr_espera_led_ms'])};",
        f"constexpr int LDR_UMBRAL_DELTA = {v(h['ldr_umbral_delta'])};",
        "// Modo de éxito en el robot: 0 = solo cinemática directa, 1 = solo LDR, 2 = LDR y cinemática directa",
        f"constexpr int MODO_EXITO = {modo};",
        f"constexpr int GUARDAR_CADA_EPISODIOS = {v(h['guardar_cada_episodios'])};",
        "",
        f'#define CONFIG_HUELLA "{huella}"',
        "",
    ]
    return "\n".join(L)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--verificar", action="store_true")
    args = ap.parse_args()
    nuevo = generar()
    if args.verificar:
        actual = DESTINO.read_text(encoding="utf-8") if DESTINO.exists() else ""
        if actual != nuevo:
            print("config.h NO coincide con robot_params.json: regenerar."); sys.exit(1)
        print("config.h sincronizado con robot_params.json"); sys.exit(0)
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    DESTINO.write_text(nuevo, encoding="utf-8")
    print("Escrito", DESTINO.relative_to(RAIZ))
