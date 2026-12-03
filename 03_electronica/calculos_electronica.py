"""Cálculos de diseño de la electrónica (resultados TEÓRICOS; ninguno sustituye una medición).

Los parámetros del hardware se leen de config/robot_params.json (fuente única). Los valores que no
están en ese archivo (Vf del LED, resistencias de la LDR, ruido del ADC, corrientes del servo) son
SUPUESTOS explícitos marcados como tales: sirven para dimensionar, no son datos medidos.

Secciones (numeradas como en 03_electronica/README.md):
  C1  Presupuesto de corriente y caída en los capacitores de desacoplo
  C2  PWM de los servos: periodo, ciclo útil y cuantización del pulso
  C3  Divisor de la LDR: resistencia fija óptima R* = sqrt(R_on * R_off)
  C4  ADC: resolución, ruido promediado y tiempo por medición
  C5  LED del botón: corriente y potencias
  C6  Detección diferencial: probabilidad de falso positivo y falso negativo
  C7  Tiempo por paso y por episodio; memoria de las tablas Q

Uso: python3 03_electronica/calculos_electronica.py
"""
import json
import math
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
P = json.loads((RAIZ / "config" / "robot_params.json").read_text(encoding="utf-8"))
HW = P["hardware"]


def v(clave):
    return HW[clave]["valor"]


# ----------------------------------------------------------------- parámetros del repositorio
VCC = 3.3                                   # pin 3V3 del ESP32 (nominal) [V]
ADC_MAX = 4095                              # analogReadResolution(12) en robot.cpp
R1 = v("r_divisor_ohm")                     # resistencia fija del divisor [Ω] (provisional)
R2 = v("r_led_ohm")                         # resistencia del LED [Ω]
C1 = v("c_desacoplo_uF") * 1e-6             # electrolítico [F] (provisional)
PULSOS = {"hombro": v("servo_hombro_pulsos_us"), "codo": v("servo_codo_pulsos_us")}  # [0°, 90°, 180°] (D-14)
T_ASENT = v("tiempo_asentamiento_ms")
N_MUESTRAS = v("ldr_muestras")
T_LED = v("ldr_espera_led_ms")
UMBRAL = v("ldr_umbral_delta")
DQ = P["mdp_preliminar"]["delta_q_deg"]
MAX_PASOS = P["mdp_preliminar"]["max_pasos_episodio"]

# ----------------------------------------------------------------- SUPUESTOS (a reemplazar por mediciones)
VF_ROJO = 2.0            # caída directa típica de un LED rojo de 5 mm [V] — supuesto, depende del modelo
R_LDR_ESCENARIOS = {     # resistencia de la LDR [Ω] — escenarios hipotéticos, NO medidos
    "A: ambiente brillante": (8_000, 2_000),     # (LED apagado = R_off, LED encendido = R_on)
    "B: ambiente de interior": (20_000, 3_000),
    "C: ambiente tenue": (100_000, 5_000),
}
SIGMA_DELTA = (50, 100, 200, 400)   # dispersión total del delta (ruido + deriva de la luz ambiente) [cuentas] — supuesto
FS_ADC = 3.1             # tensión de fondo de escala con atenuación de 11 dB [V] — referencia a verificar


def divisor(r_ldr, rf=R1):
    """LDR hacia 3,3 V y Rf hacia GND: V_N1 = VCC * Rf / (Rf + R_LDR)   (ec. 6 del README)."""
    return VCC * rf / (rf + r_ldr)


def cuentas(vn):
    """Conversión ideal y lineal del ADC (sin la no linealidad real del ESP32)."""
    return min(ADC_MAX, round(vn / FS_ADC * ADC_MAX))


def q_gauss(x):
    """Cola superior de la normal estándar: Q(x) = P(Z > x)."""
    return 0.5 * math.erfc(x / math.sqrt(2))


E12 = [1.0, 1.2, 1.5, 1.8, 2.2, 2.7, 3.3, 3.9, 4.7, 5.6, 6.8, 8.2]


def e12_cercano(r):
    dec = 10 ** math.floor(math.log10(r))
    cand = [m * dec * k for m in E12 for k in (1, 10)]
    return min(cand, key=lambda c: abs(math.log(c / r)))


def main():
    print("Todos los resultados son TEÓRICOS. Supuestos marcados en el código fuente.\n")

    # C1 ----------------------------------------------------------------------------------
    print("C1) Presupuesto de corriente")
    i_led = (VCC - VF_ROJO) / R2
    i_div = VCC / (R1 + min(r for _, r in R_LDR_ESCENARIOS.values()))
    print(f"  Rama 3,3 V: LED {i_led * 1e3:.2f} mA + divisor (máx.) {i_div * 1e3:.2f} mA "
          f"= {(i_led + i_div) * 1e3:.2f} mA (desde el regulador de la placa)")
    print("  Rama 5 V (servos): la corriente del SG90 no está especificada por el fabricante;")
    print("  se dimensiona con corrientes supuestas por servo y se compara con la fuente de 2 A:")
    for i_servo in (0.25, 0.5, 0.75):
        tot = 2 * i_servo
        print(f"    I_servo = {i_servo:.2f} A -> 2 servos = {tot:.2f} A  ({tot / 2.0 * 100:.0f} % de 2 A)")
    print(f"  Caída del electrolítico durante un transitorio que la fuente no alcanza a cubrir, ΔV = I·Δt/C (C1 = {C1 * 1e6:.0f} µF):")
    for i_pico, dt_ms in ((0.5, 0.5), (0.5, 1.0), (1.0, 1.0)):
        print(f"    I = {i_pico:.1f} A, Δt = {dt_ms:.1f} ms -> ΔV = {i_pico * dt_ms * 1e-3 / C1:.2f} V")

    # C2 ----------------------------------------------------------------------------------
    print("\nC2) PWM de los servos (setPeriodHertz(50) en robot.cpp)")
    T = 20_000
    pmin = min(min(pp) for pp in PULSOS.values()); pmax = max(max(pp) for pp in PULSOS.values())
    print(f"  Periodo T = {T} µs; pulsos calibrados {pmin}–{pmax} µs -> ciclo útil {pmin / T * 100:.2f} %–{pmax / T * 100:.2f} %")
    kmin = float("inf")
    for nom, (p0, p90, p180) in PULSOS.items():
        k1, k2 = (p90 - p0) / 90, (p180 - p90) / 90
        kmin = min(kmin, abs(k1), abs(k2))
        print(f"  {nom:6s}: tramo 0–90° k = {k1:.3f} µs/°, tramo 90–180° k = {k2:.3f} µs/° "
              f"(signo negativo: servo invertido); un paso de {DQ}° = {abs(k1) * DQ:.1f} / {abs(k2) * DQ:.1f} µs")
    print(f"  Redondeo al µs entero (lroundf): error máximo 0,5 µs = {0.5 / kmin:.3f}° (despreciable frente a {DQ}°)")
    print(f"  Temporizador LEDC de 16 bits (README de ESP32Servo): 1 cuenta = {T / 2 ** 16:.3f} µs = {T / 2 ** 16 / kmin:.3f}° (peor tramo)")

    # C3 ----------------------------------------------------------------------------------
    print("\nC3) Resistencia fija óptima del divisor: R* = sqrt(R_on · R_off)  (escenarios hipotéticos)")
    print(f"  {'Escenario':26s} {'R_off':>8s} {'R_on':>7s} {'R*':>8s} {'E12':>7s} | ΔV(R*)  ΔV(R1={R1 / 1e3:g}k)  Δcuentas(R1)")
    for nombre, (roff, ron) in R_LDR_ESCENARIOS.items():
        rs = math.sqrt(ron * roff)
        dv_opt = divisor(ron, rs) - divisor(roff, rs)
        dv_r1 = divisor(ron) - divisor(roff)
        dc = cuentas(divisor(ron)) - cuentas(divisor(roff))
        print(f"  {nombre:26s} {roff:8d} {ron:7d} {rs:8.0f} {e12_cercano(rs):7.0f} | {dv_opt:5.2f} V  {dv_r1:5.2f} V      {dc:5d}")
    print("  (Con R1 fijo, el umbral de 400 cuentas solo se cumple si Δcuentas > 400 en el escenario real.)")

    # C4 ----------------------------------------------------------------------------------
    print("\nC4) ADC")
    print(f"  LSB nominal = FS/4096: con 3,3 V -> {3.3 / 4096 * 1e3:.2f} mV; con FS ≈ {FS_ADC} V (11 dB, a verificar) -> {FS_ADC / 4096 * 1e3:.2f} mV")
    print(f"  Promedio de N = {N_MUESTRAS} lecturas: el ruido blanco se reduce en sqrt(N) = {math.sqrt(N_MUESTRAS):.2f}")
    print(f"  Delta = encendido − apagado: σ_Δ = sqrt(2)·σ/sqrt(N) = {math.sqrt(2 / N_MUESTRAS):.3f}·σ")
    print(f"  Espera del LED: {T_LED} ms antes de cada promedio. El tiempo de respuesta de la GL5528 (decenas de ms")
    print("  según su hoja de datos, no verificada aquí) puede superar esta espera: verificar con el comando 'ldr'.")

    # C5 ----------------------------------------------------------------------------------
    print(f"\nC5) LED rojo (Vf supuesto {VF_ROJO} V, R2 = {R2} Ω, salida GPIO ideal a 3,3 V)")
    print(f"  I = (3,3 − Vf)/R2 = {i_led * 1e3:.2f} mA;  P_R2 = I²·R2 = {i_led ** 2 * R2 * 1e3:.1f} mW;"
          f"  P_LED = Vf·I = {VF_ROJO * i_led * 1e3:.1f} mW")
    for vf in (1.8, 2.2):
        print(f"  Sensibilidad: Vf = {vf} V -> I = {(VCC - vf) / R2 * 1e3:.2f} mA")
    print("  La caída interna del pin GPIO reduce I respecto de este valor ideal.")

    # C6 ----------------------------------------------------------------------------------
    print(f"\nC6) Falsos positivos y negativos con el umbral U = {UMBRAL} cuentas (modelo gaussiano)")
    print("  P_FP = Q((U − μ0)/σ_Δ), μ0 = delta medio lejos del botón;  P_FN = Q((μ1 − U)/σ_Δ), μ1 = delta sobre el botón")
    print("  Con σ_Δ igual en ambos casos, el umbral que iguala ambos errores es U* = (μ0 + μ1)/2.")
    print(f"  Ruido del ADC solo: σ_Δ = 0,5·σ (N = {N_MUESTRAS}); con σ de decenas de cuentas el ruido no limita.")
    print("  Lo que limita es la deriva del ambiente y la geometría; se tabula una dispersión total supuesta:")
    mu0 = 0
    for nombre, (roff, ron) in R_LDR_ESCENARIOS.items():
        mu1 = cuentas(divisor(ron)) - cuentas(divisor(roff))
        fila = "  ".join(f"σΔ={s}: FP {q_gauss((UMBRAL - mu0) / s):.1e} FN {q_gauss((mu1 - UMBRAL) / s):.1e}" for s in SIGMA_DELTA)
        print(f"  {nombre} (μ1 = {mu1}, U* = {(mu0 + mu1) // 2}):")
        print(f"    {fila}")
    print("  μ0 = 0 supone que el LED no ilumina la LDR fuera del botón; reflejos y luz dispersa lo aumentan.")
    print("  El delta decrece de forma continua con la distancia lateral LDR–LED: U fija el radio efectivo de")
    print("  detección, que solo puede obtenerse midiendo delta frente a la distancia (protocolo de calibración).")

    # C7 ----------------------------------------------------------------------------------
    print("\nC7) Tiempo por paso, por episodio y memoria")
    t_paso = T_ASENT + 2 * T_LED
    print(f"  Paso ≈ TIEMPO_ASENTAMIENTO_MS + 2·LDR_ESPERA_LED_MS = {t_paso} ms (+ 2·{N_MUESTRAS} lecturas ADC, sin medir)")
    print(f"  Episodio truncado ({MAX_PASOS} pasos) ≈ {MAX_PASOS * t_paso / 1000:.1f} s, sin contar el regreso a la pose inicial")
    b = 4 * 1147 * 4 * 4
    print(f"  Tablas Q: 4 objetivos × 1147 estados × 4 acciones × 4 B = {b} B = {b / 1024:.1f} KiB")
    print("  NVS por defecto 0x5000 = 20 KiB (no alcanza) -> LittleFS en la partición spiffs (0x160000 = 1,375 MiB)")


if __name__ == "__main__":
    main()
