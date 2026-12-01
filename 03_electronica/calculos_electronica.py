"""Cálculos de diseño de la electrónica (resultados TEÓRICOS, a confirmar con mediciones).

1. Divisor de la LDR: voltaje y lectura ADC para distintas resistencias de la LDR.
2. Resistencia del LED del botón según su color (caída directa típica).
3. Presupuesto de memoria de las tablas Q.

Uso: python3 03_electronica/calculos_electronica.py
"""
VCC = 3.3            # alimentación del divisor desde el pin 3V3 del ESP32 [V]
ADC_MAX = 4095       # ADC de 12 bits


def divisor(r_ldr, r_fija):
    """LDR arriba (a 3,3 V), resistencia fija abajo (a GND): V = VCC * Rf / (Rf + R_LDR)."""
    v = VCC * r_fija / (r_fija + r_ldr)
    return v, round(v / VCC * ADC_MAX)   # aproximación lineal ideal del ADC


def main():
    print("1) Divisor de la LDR (V en voltios, cuentas ADC ideales 0-4095)")
    casos = [("LED muy cerca / luz intensa", 500), ("LED a pocos mm", 1_000), ("luz de laboratorio intensa", 3_000),
             ("luz de interior típica", 10_000), ("penumbra", 50_000), ("oscuridad", 1_000_000)]
    print(f"{'Condición':30s} {'R_LDR':>9s} | {'Rf=4,7 kΩ':>18s} | {'Rf=10 kΩ':>18s}")
    for nombre, r in casos:
        v47, c47 = divisor(r, 4_700)
        v10, c10 = divisor(r, 10_000)
        print(f"{nombre:30s} {r:>8d}Ω | {v47:5.2f} V {c47:5d} cts | {v10:5.2f} V {c10:5d} cts")

    print("\n2) Resistencia en serie con el LED del botón (desde un GPIO de 3,3 V, I objetivo 8 mA)")
    for color, vf in [("rojo", 2.0), ("amarillo", 2.1), ("verde", 2.2), ("azul/blanco", 3.0)]:
        r = (VCC - vf) / 0.008
        print(f"  {color:12s} Vf≈{vf:.1f} V -> R = {r:6.0f} Ω" + ("  (margen insuficiente: usar transistor a 5 V)" if vf >= 2.8 else ""))
    print("  azul/blanco desde 5 V con transistor, I = 15 mA: R = (5 - 3,0 - 0,2) / 0,015 = "
          f"{(5 - 3.0 - 0.2) / 0.015:.0f} Ω")

    print("\n3) Memoria de las tablas Q")
    b = 4 * 1147 * 4 * 4
    print(f"  4 objetivos x 1147 estados x 4 acciones x 4 bytes = {b} bytes = {b / 1024:.1f} KiB")
    print("  NVS por defecto ≈ 20 KiB (no alcanza) -> LittleFS (partición de datos de ~1,4 MiB en la tabla por defecto)")


if __name__ == "__main__":
    main()
