"""Genera las figuras SVG de 03_electronica/figuras/ (esquemas eléctricos y diagramas de arquitectura).

Pines y valores de los componentes se leen de config/robot_params.json (fuente única), así que las
figuras coinciden con config.h y con el firmware. La lista de redes (NETLIST) define la conectividad
del esquema completo; `verificar_netlist()` comprueba que cada red tenga al menos dos terminales y que
los pines coincidan con la configuración.

Convención de colores: alimentación (rojo) · tierra (negro) · PWM (azul) · analógica (verde) · digital (naranja)

Uso: python3 03_electronica/generar_figuras.py      (requiere: pip install schemdraw matplotlib)
Salida: 03_electronica/figuras/figN_*.svg  (y .png de vista previa, no versionados)
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import schemdraw  # noqa: E402
import schemdraw.elements as elm  # noqa: E402
import schemdraw.flow as flow  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "03_electronica" / "figuras"
HW = json.loads((RAIZ / "config" / "robot_params.json").read_text(encoding="utf-8"))["hardware"]

PIN_HOMBRO, PIN_CODO = HW["pin_servo_hombro"]["valor"], HW["pin_servo_codo"]["valor"]
PIN_LDR, PIN_LED = HW["pin_ldr"]["valor"], HW["pin_led_boton"]["valor"]
R1, R2 = HW["r_divisor_ohm"]["valor"], HW["r_led_ohm"]["valor"]
C1, C2 = HW["c_desacoplo_uF"]["valor"], HW["c_ceramico_nF"]["valor"]

ROJO, NEGRO, AZUL, VERDE, NARANJA, GRIS = "#b03a2e", "#000000", "#1f4fa8", "#1e8449", "#b9770e", "#555555"
schemdraw.use("matplotlib")
schemdraw.config(fontsize=11, font="DejaVu Sans", bgcolor="white", lw=1.4, margin=0.8)

# Lista de redes del esquema completo: red -> terminales (componente.pin)
NETLIST = {
    "+5V_SERVO": ["V1.+", "C1.+", "C2.1", "J1.V+", "J2.V+"],
    "GND": ["V1.-", "C1.-", "C2.2", "J1.GND", "J2.GND", "U1.GND", "R1.2", "D1.K"],
    "+3V3": ["U1.3V3", "LDR1.1"],
    "PWM_HOMBRO": [f"U1.GPIO{PIN_HOMBRO}", "J1.SIG"],
    "PWM_CODO": [f"U1.GPIO{PIN_CODO}", "J2.SIG"],
    "LED_ON": [f"U1.GPIO{PIN_LED}", "R2.1"],
    "N2": ["R2.2", "D1.A"],
    "LDR_ADC (N1)": [f"U1.GPIO{PIN_LDR}", "LDR1.2", "R1.1"],
}


def verificar_netlist():
    pines = {t for ts in NETLIST.values() for t in ts}
    assert all(len(ts) >= 2 for ts in NETLIST.values()), "red con un solo terminal"
    assert len(pines) == sum(len(ts) for ts in NETLIST.values()), "terminal conectado a dos redes"
    for p in (PIN_HOMBRO, PIN_CODO, PIN_LDR, PIN_LED):
        assert f"U1.GPIO{p}" in pines, f"GPIO{p} sin conectar"
    assert 34 <= PIN_LDR <= 39 or PIN_LDR in (32, 33, 36, 39), "la LDR debe ir a un pin de ADC1"


def ohm(r):
    return (f"{r / 1000:g} kΩ" if r >= 1000 else f"{r:g} Ω").replace(".", ",")


def guardar(d, nombre):
    SALIDA.mkdir(parents=True, exist_ok=True)
    d.save(str(SALIDA / f"{nombre}.svg"))
    d.save(str(SALIDA / f"{nombre}.png"), dpi=110)


def leyenda(d, x, y, items):
    for i, (c, t) in enumerate(items):
        yy = y - 0.55 * i
        d.add(elm.Line().at((x, yy)).right(0.9).color(c).linewidth(2.2))
        d.add(elm.Label().at((x + 1.1, yy)).label(t, loc="right", fontsize=9, halign="left"))


def terminal(d, xy, texto, color, lado="right"):
    """Terminal abierto (pin del ESP32) con su rótulo."""
    d.add(elm.Dot(open=True).at(xy).color(color))
    d.add(elm.Label().at((xy[0] + (0.25 if lado == "right" else -0.25), xy[1])).label(
        texto, fontsize=10, halign="left" if lado == "right" else "right", color=color))


def etiqueta(d, xy, red, color, hacia="right", ancho=2.4):
    """Etiqueta de red: los puntos con la misma etiqueta están eléctricamente unidos."""
    t = elm.Tag(width=ancho).at(xy).label(red, fontsize=9).color(color)
    d.add(t.right() if hacia == "right" else t.left())


def conector_servo(d, x, y_vp, nombre):
    """Conector del cable del servo. Pines (arriba a abajo): V+ (rojo), SIG (naranja), GND (café)."""
    d.add(elm.Header(rows=3, cols=1, pinsright=["V+ (rojo)", "SIG (naranja)", "GND (café)"],
                     shownumber=False, pinspacing=1.0).anchor("pin1").at((x, y_vp)).label(nombre, loc="top"))


CONEXIONES = []   # (figura, componente, extremo inicial, extremo final) para la verificación geométrica


def comp(d, elemento, a, b, figura, nombre):
    """Componente de dos terminales definido por sus dos extremos exactos (nodos a y b)."""
    e = d.add(elemento.endpoints(a, b))
    CONEXIONES.append((figura, nombre, a, b, (round(e.start[0], 3), round(e.start[1], 3)), (round(e.end[0], 3), round(e.end[1], 3))))
    return e


def verificar_geometria():
    """Cada componente debe empezar y terminar exactamente en los nodos indicados."""
    for fig, nombre, a, b, s, e in CONEXIONES:
        assert (abs(s[0] - a[0]) < 1e-6 and abs(s[1] - a[1]) < 1e-6 and abs(e[0] - b[0]) < 1e-6 and abs(e[1] - b[1]) < 1e-6), \
            f"{fig}: {nombre} no termina en sus nodos ({s}->{e}, esperado {a}->{b})"


def linea(d, a, b, color, ancho=1.4):
    d.add(elm.Line().endpoints(a, b).color(color).linewidth(ancho))


# ---------------------------------------------------------------- Figura 2: alimentación y desacoplo
def fig_alimentacion():
    F = "fig2"
    with schemdraw.Drawing(show=False) as d:
        y5, yg = 4.0, 0.0
        comp(d, elm.SourceV().label("V1\nfuente externa\n5 V, 2 A", loc="left", ofst=0.35), (0, yg), (0, y5), F, "V1")
        linea(d, (0, y5), (17.6, y5), ROJO, 2)
        linea(d, (0, yg), (20.6, yg), NEGRO, 2)
        d.add(elm.Label().at((0.3, y5 + 0.4)).label("+5V_SERVO", fontsize=9, halign="left", color=ROJO))
        d.add(elm.Label().at((0.3, yg - 0.45)).label("GND", fontsize=9, halign="left"))
        for x, cap, nom, txt in ((2.6, lambda: elm.Capacitor(polar=True), "C1", f"C1\n{C1} µF\n≥ 10 V"), (4.8, lambda: elm.Capacitor(), "C2", f"C2\n{C2} nF")):
            d.add(elm.Dot().at((x, y5)))
            d.add(elm.Dot().at((x, yg)))
            comp(d, cap().label(txt, loc="bottom", ofst=0.3), (x, y5), (x, yg), F, nom)
        for xv, nombre, pin in ((9.6, "J1  servo hombro (SG90)", PIN_HOMBRO), (17.6, "J2  servo codo (SG90)", PIN_CODO)):
            xj = xv + 1.2
            conector_servo(d, xj, 3.0, nombre)
            if xv < 17:
                d.add(elm.Dot().at((xv, y5)))
            linea(d, (xv, y5), (xv, 3.0), ROJO)
            linea(d, (xv, 3.0), (xj, 3.0), ROJO)
            d.add(elm.Dot().at((xv, yg)))
            linea(d, (xv, yg), (xv, 1.0), NEGRO)
            linea(d, (xv, 1.0), (xj, 1.0), NEGRO)
            linea(d, (xv - 1.4, 2.0), (xj, 2.0), AZUL, 2)
            terminal(d, (xv - 1.4, 2.0), f"GPIO{pin}", AZUL, lado="left")
        terminal(d, (20.6, yg), "GND del ESP32 (tierra común)", NEGRO)
        d.add(elm.Ground().at((1.4, yg)))
        d.add(elm.Dot().at((1.4, yg)))
        leyenda(d, 0.0, -2.8, [(ROJO, "alimentación 5 V"), (AZUL, "señal PWM"), (NEGRO, "tierra común")])
        guardar(d, "fig2_alimentacion")


# ---------------------------------------------------------------- Figura 3: divisor de la LDR
def fig_divisor():
    F = "fig3"
    with schemdraw.Drawing(show=False) as d:
        d.add(elm.Vdd().at((0, 0)).label("+3V3 (pin 3V3 del ESP32)").color(ROJO))
        comp(d, elm.PhotoresistorIEC().label("LDR1  GL5528\n(extremo del eslabón 2)", loc="bottom", ofst=0.3).color(ROJO), (0, 0), (0, -3), F, "LDR1")
        d.add(elm.Dot().at((0, -3)).label("N1", loc="left", ofst=0.15))
        linea(d, (0, -3), (3, -3), VERDE, 2)
        terminal(d, (3, -3), f"GPIO{PIN_LDR}  (ADC1_CH6, solo entrada)", VERDE)
        comp(d, elm.Resistor().label(f"R1\n{ohm(R1)}", loc="bottom", ofst=0.3), (0, -3), (0, -6), F, "R1")
        d.add(elm.Ground().at((0, -6)))
        leyenda(d, 0.0, -7.7, [(ROJO, "alimentación 3,3 V"), (VERDE, "señal analógica"), (NEGRO, "tierra")])
        guardar(d, "fig3_divisor_ldr")


# ---------------------------------------------------------------- Figura 4: LED del botón
def fig_led():
    F = "fig4"
    with schemdraw.Drawing(show=False) as d:
        terminal(d, (0, 0), f"GPIO{PIN_LED}", NARANJA, lado="left")
        linea(d, (0, 0), (1, 0), NARANJA, 2)
        comp(d, elm.Resistor().label(f"R2\n{ohm(R2)}", loc="top").color(NARANJA), (1, 0), (4, 0), F, "R2")
        d.add(elm.Dot().at((4, 0)).label("N2", loc="top", ofst=0.15))
        comp(d, elm.LED().label("D1  LED rojo 5 mm\n(botón objetivo)", loc="bottom", ofst=0.3), (4, 0), (4, -2.6), F, "D1")
        d.add(elm.Ground().at((4, -2.6)))
        leyenda(d, 0.0, -3.7, [(NARANJA, "señal digital (GPIO)"), (NEGRO, "tierra")])
        guardar(d, "fig4_led")


# ---------------------------------------------------------------- Figura 5: esquema eléctrico completo
def fig_completo():
    F = "fig5"
    with schemdraw.Drawing(show=False) as d:
        pines = [("3V3", "v33", ROJO, "+3V3"), (f"GPIO{PIN_LDR}", "gldr", VERDE, "LDR_ADC"),
                 (f"GPIO{PIN_LED}", "gled", NARANJA, "LED_ON"), (f"GPIO{PIN_HOMBRO}", "gh", AZUL, "PWM_HOMBRO"),
                 (f"GPIO{PIN_CODO}", "gc", AZUL, "PWM_CODO"), ("GND", "gnd", NEGRO, "GND")]
        u1 = d.add(elm.Ic(pins=[elm.IcPin(name=n, side="R", anchorname=a) for n, a, _, _ in pines] +
                       [elm.IcPin(name="USB", side="L", anchorname="usb")],
                       size=(3.4, 6.0), pinspacing=0.9).at((0, 0)).label("U1  ESP32 DevKit V1", loc="top", fontsize=11))
        for n, a, c, red in pines:
            p = getattr(u1, a)
            linea(d, p, (p[0] + 1.0, p[1]), c, 2)
            etiqueta(d, (p[0] + 1.0, p[1]), red, c)
        linea(d, u1.usb, (u1.usb[0] - 1.0, u1.usb[1]), GRIS)
        d.add(elm.Label().at((u1.usb[0] - 1.2, u1.usb[1])).label("USB → PC\n(alimentación 5 V\ny datos serie)", fontsize=9, halign="right"))

        # A. Alimentación y servos
        x0, y5, yg = 10.0, 5.0, 2.0
        d.add(elm.Label().at((x0 - 1.6, y5 + 1.5)).label("A. Alimentación y servos", fontsize=10, halign="left", color=GRIS))
        comp(d, elm.SourceV().label("V1\n5 V, 2 A", loc="left", ofst=0.3), (x0, yg), (x0, y5), F, "V1")
        linea(d, (x0, y5), (x0 + 6.0, y5), ROJO, 2)
        linea(d, (x0, yg), (x0 + 6.0, yg), NEGRO, 2)
        for x, cap, nom, txt in ((x0 + 2.0, lambda: elm.Capacitor(polar=True), "C1", f"C1\n{C1} µF"), (x0 + 4.0, lambda: elm.Capacitor(), "C2", f"C2\n{C2} nF")):
            d.add(elm.Dot().at((x, y5)))
            d.add(elm.Dot().at((x, yg)))
            comp(d, cap().label(txt, loc="bottom", ofst=0.2), (x, y5), (x, yg), F, nom)
        etiqueta(d, (x0 + 6.0, y5), "+5V_SERVO", ROJO)
        etiqueta(d, (x0 + 6.0, yg), "GND", NEGRO, ancho=1.4)
        d.add(elm.Ground().at((x0 + 1.0, yg)))
        d.add(elm.Dot().at((x0 + 1.0, yg)))
        for k, (nombre, red) in enumerate((("J1  servo hombro (SG90)", "PWM_HOMBRO"), ("J2  servo codo (SG90)", "PWM_CODO"))):
            xj, yj = x0 + 13.0, 5.6 - 4.0 * k
            conector_servo(d, xj, yj, nombre)
            etiqueta(d, (xj, yj), "+5V_SERVO", ROJO, hacia="left")
            etiqueta(d, (xj, yj - 1), red, AZUL, hacia="left", ancho=2.6)
            etiqueta(d, (xj, yj - 2), "GND", NEGRO, hacia="left", ancho=1.4)

        # B. Divisor de la LDR
        xb, yb = 10.0, -4.0
        d.add(elm.Label().at((xb - 1.6, yb + 2.1)).label("B. Divisor de tensión de la LDR", fontsize=10, halign="left", color=GRIS))
        etiqueta(d, (xb, yb), "+3V3", ROJO, hacia="left", ancho=1.4)
        comp(d, elm.PhotoresistorIEC().label("LDR1\nGL5528", loc="top").color(ROJO), (xb, yb), (xb + 2.6, yb), F, "LDR1")
        d.add(elm.Dot().at((xb + 2.6, yb)))
        d.add(elm.Label().at((xb + 2.75, yb + 0.3)).label("N1", fontsize=9, halign="left"))
        comp(d, elm.Resistor().label(f"R1\n{ohm(R1)}", loc="top"), (xb + 2.6, yb), (xb + 5.2, yb), F, "R1")
        d.add(elm.Ground().at((xb + 5.2, yb)))
        linea(d, (xb + 2.6, yb), (xb + 2.6, yb - 1.2), VERDE, 2)
        etiqueta(d, (xb + 2.6, yb - 1.2), "LDR_ADC", VERDE)

        # C. LED del botón
        xc, yc = 10.0, -8.4
        d.add(elm.Label().at((xc - 1.6, yc + 1.8)).label("C. Activación del LED del botón", fontsize=10, halign="left", color=GRIS))
        etiqueta(d, (xc, yc), "LED_ON", NARANJA, hacia="left")
        comp(d, elm.Resistor().label(f"R2\n{ohm(R2)}", loc="top").color(NARANJA), (xc, yc), (xc + 2.6, yc), F, "R2")
        d.add(elm.Dot().at((xc + 2.6, yc)))
        d.add(elm.Label().at((xc + 2.75, yc - 0.35)).label("N2", fontsize=9, halign="left"))
        comp(d, elm.LED().label("D1  LED rojo", loc="top"), (xc + 2.6, yc), (xc + 5.0, yc), F, "D1")
        d.add(elm.Ground().at((xc + 5.0, yc)))

        leyenda(d, -4.0, -5.5, [(ROJO, "alimentación"), (NEGRO, "tierra"), (AZUL, "PWM"),
                                (VERDE, "analógica"), (NARANJA, "digital"), (GRIS, "USB (PC)")])
        d.add(elm.Label().at((-4.0, -9.2)).label("Las etiquetas de red con el mismo nombre\nestán eléctricamente unidas.", fontsize=9, halign="left"))
        guardar(d, "fig5_esquema_completo")


# ---------------------------------------------------------------- diagramas de bloques
def caja(d, xy, texto, w=3.6, h=1.3, color=NEGRO):
    return d.add(flow.Box(w=w, h=h).at(xy).anchor("center").label(texto, fontsize=10).color(color))


def flecha(d, a, b, color=NEGRO, texto=None, lado="top", estilo="-"):
    f = d.add(elm.Wire(estilo, arrow="->").at(a).to(b).color(color))
    if texto:
        f.label(texto, loc=lado, fontsize=9, color=color)
    return f


def camino(d, puntos, color=NEGRO, flecha_final=True):
    """Trayectoria ortogonal por puntos; flecha solo en el último tramo."""
    for i in range(len(puntos) - 1):
        ultimo = i == len(puntos) - 2
        d.add(elm.Wire("-", arrow="->" if (ultimo and flecha_final) else None).at(puntos[i]).to(puntos[i + 1]).color(color))


# ---------------------------------------------------------------- Figura 1: arquitectura funcional
def fig_arquitectura():
    with schemdraw.Drawing(show=False) as d:
        pc = caja(d, (0, 0), "PC\nmonitor serie y\nregistrar_serial.py", w=3.8, h=1.7)
        esp = caja(d, (6.5, 0), "ESP32 DevKit V1\nagente Q-Learning\n(firmware)", w=3.8, h=1.7)
        sh = caja(d, (13, 1.6), "Servo SG90\nhombro (q1)", w=3.2)
        sc = caja(d, (13, -1.6), "Servo SG90\ncodo (q2)", w=3.2)
        brazo = caja(d, (19, 0), "Brazo planar 2GDL\nL1 = L2 = 100 mm", w=3.8, h=1.7)
        ldr = caja(d, (13, -5.2), "LDR GL5528 + R1\nextremo del eslabón 2", w=3.8)
        led = caja(d, (19, -5.2), "LED rojo + R2\nbotón objetivo", w=3.6)
        fte = caja(d, (13, 5.0), "Fuente externa\n5 V, 2 A", w=3.2, color=ROJO)
        camino(d, [(pc.E[0], 0.3), (esp.W[0], 0.3)], GRIS)
        camino(d, [(esp.W[0], -0.3), (pc.E[0], -0.3)], GRIS)
        d.add(elm.Label().at((3.25, 1.05)).label("USB serie\n115200 baud", fontsize=9, color=GRIS))
        camino(d, [(esp.E[0], 0.4), (10.0, 0.4), (10.0, sh.W[1]), sh.W], AZUL)
        camino(d, [(esp.E[0], -0.4), (10.0 + 0.4, -0.4), (10.4, sc.W[1]), sc.W], AZUL)
        d.add(elm.Label().at((10.0, 2.0)).label(f"PWM GPIO{PIN_HOMBRO}", fontsize=9, color=AZUL, halign="right"))
        d.add(elm.Label().at((10.4, -2.0)).label(f"PWM GPIO{PIN_CODO}", fontsize=9, color=AZUL, halign="right"))
        camino(d, [sh.E, (16.0, sh.E[1]), (16.0, 0.4), (brazo.W[0], 0.4)], NEGRO)
        camino(d, [sc.E, (16.4, sc.E[1]), (16.4, -0.4), (brazo.W[0], -0.4)], NEGRO)
        d.add(elm.Label().at((16.2, 2.2)).label("movimiento articular", fontsize=9))
        camino(d, [fte.S, sh.N], ROJO)
        d.add(elm.Label().at((13.2, 3.4)).label("5 V (también al servo del codo)", fontsize=9, color=ROJO, halign="left"))
        camino(d, [ldr.W, (esp.S[0] + 0.6, ldr.W[1]), (esp.S[0] + 0.6, esp.S[1])], VERDE)
        d.add(elm.Label().at((9.6, -4.9)).label(f"analógica GPIO{PIN_LDR}", fontsize=9, color=VERDE, halign="center"))
        camino(d, [(esp.S[0] - 0.6, esp.S[1]), (esp.S[0] - 0.6, -7.2), (led.S[0], -7.2), led.S], NARANJA)
        d.add(elm.Label().at((12.8, -7.6)).label(f"digital GPIO{PIN_LED} (LED encendido / apagado)", fontsize=9, color=NARANJA))
        camino(d, [led.W, ldr.E], GRIS)
        d.add(elm.Label().at((16.6, -4.85)).label("luz", fontsize=9, color=GRIS))
        camino(d, [brazo.S, (brazo.S[0], led.N[1])], GRIS)
        d.add(elm.Label().at((19.2, -2.6)).label("ubica la LDR\nsobre el botón", fontsize=9, color=GRIS, halign="left"))
        guardar(d, "fig1_arquitectura")


# ---------------------------------------------------------------- Figura 6: arquitectura del firmware
def fig_firmware():
    with schemdraw.Drawing(show=False) as d:
        json_ = caja(d, (-7.6, 5.4), "config/robot_params.json\n(fuente única)", w=4.6, color=GRIS)
        gen = caja(d, (-7.6, 2.8), "generar_config_h.py", w=4.6, color=GRIS)
        cfg = caja(d, (-7.6, 0.2), "config.h\n(generado)", w=4.6, color=GRIS)
        ino = caja(d, (7.65, 5.0), "BrazoQLearning.ino\nsetup() · loop() · ejecutar() · episodioEntrenamiento() · evaluar()", w=17.0, h=1.4)
        mods = [(0.0, "entorno.h / .cpp\nclase Entorno: MDP,\ncinemática directa, recompensa"),
                (5.1, "agente.h / .cpp\nclase AgenteQ: tabla Q,\nε-greedy, actualizar()"),
                (10.2, "robot.h / .cpp\nclase Robot: servos,\nLED, ADC de la LDR"),
                (15.3, "almacenamiento.h / .cpp\nguardarTabla(),\ncargarTabla()")]
        cajas = [caja(d, (x, 0.2), txt, w=4.7, h=1.9) for x, txt in mods]
        d.add(elm.Line().at((ino.S[0], ino.S[1])).down(1.1).color(NEGRO))
        d.add(elm.Line().at((0.0, 3.2)).right(15.3).color(NEGRO))
        d.add(elm.Dot().at((ino.S[0], 3.2)))
        for c in cajas:
            camino(d, [(c.N[0], 3.2), c.N], NEGRO)
        camino(d, [json_.S, gen.N], GRIS)
        camino(d, [gen.S, cfg.N], GRIS)
        camino(d, [cfg.E, cajas[0].W], GRIS)
        d.add(elm.Label().at((-3.85, 0.6)).label("#include", fontsize=9, color=GRIS, halign="center"))
        s1 = caja(d, (10.2, -3.4), "ESP32Servo\n(PWM por LEDC)", w=4.0, color=AZUL)
        s2 = caja(d, (15.3, -3.4), "LittleFS\n(sistema de archivos en flash)", w=4.6, color=AZUL)
        camino(d, [cajas[2].S, s1.N], AZUL)
        camino(d, [cajas[3].S, s2.N], AZUL)
        par = caja(d, (2.55, -3.4), "test/paridad/paridad.cpp\n+ 05_simulacion/tests/test_paridad_firmware.py\n(compilado con g++ y comparado con Python en el PC)", w=9.0, h=1.8, color=VERDE)
        camino(d, [(0.0, par.N[1]), cajas[0].S], VERDE)
        camino(d, [(5.1, par.N[1]), cajas[1].S], VERDE)
        d.add(elm.Label().at((-9.8, -3.0)).label("negro: llamadas del programa principal\ngris: configuración generada\nazul: librerías externas\nverde: prueba de paridad C++ ↔ Python\nentorno y agente: C++ puro, sin Arduino\nrobot, almacenamiento y .ino: núcleo Arduino-ESP32",
                                                  fontsize=9, halign="left"))
        guardar(d, "fig6_arquitectura_firmware")


# ---------------------------------------------------------------- Figura 7: interacción agente–hardware
def fig_interaccion():
    with schemdraw.Drawing(show=False) as d:
        d.config(fontsize=10)
        ini = d.add(flow.Start(w=3.8, h=1.1).label("Estado s = (q1, q2)"))
        d.add(flow.Arrow().down(0.8))
        d.add(flow.Box(w=5.4, h=1.2).label("AgenteQ::elegirAccion(s, ε)\nacción a (ε-greedy)"))
        d.add(flow.Arrow().down(0.8))
        d.add(flow.Box(w=5.4, h=1.2).label("Entorno::siguiente(a)\npose s′ y bandera «fuera»"))
        d.add(flow.Arrow().down(0.8))
        d.add(flow.Box(w=5.4, h=1.8).label(f"Robot::moverA(q1′, q2′)\nsolo si no hay «fuera»\nPWM GPIO{PIN_HOMBRO} / GPIO{PIN_CODO}\n+ TIEMPO_ASENTAMIENTO_MS").color(AZUL))
        d.add(flow.Arrow().down(0.8))
        d.add(flow.Box(w=5.4, h=1.6).label(f"Robot::detectaObjetivo()\nLED off → ADC; LED on → ADC\nΔ = on − off ≥ LDR_UMBRAL_DELTA").color(VERDE))
        d.add(flow.Arrow().down(0.8))
        d.add(flow.Box(w=5.4, h=1.4).label("Entorno::completar()\nrecompensa r, terminado, truncado"))
        d.add(flow.Arrow().down(0.8))
        d.add(flow.Box(w=5.4, h=1.2).label("AgenteQ::actualizar(s, a, r, s′)\nregla de Q-Learning"))
        d.add(flow.Arrow().down(0.8))
        h = d.add(flow.Decision(w=5.2, h=2.2, S="sí", E="no").label("¿terminado, truncado\no parada?"))
        d.add(flow.Arrow().at(h.S).down(0.8))
        d.add(flow.Box(w=5.4, h=1.4).label("episodios[obj] += 1\nSerial.printf(\"EP,…\")\nfin del episodio"))
        xl = ini.E[0] + 3.6
        camino(d, [h.E, (xl, h.E[1]), (xl, ini.E[1]), ini.E], NEGRO)
        d.add(elm.Label().at((xl + 0.2, (ini.E[1] + h.E[1]) / 2)).label("s ← s′", fontsize=10, halign="left"))
        d.add(elm.Label().at((-8.4, -10.0)).label("azul: actuadores (PWM)\nverde: sensor óptico (LED + ADC)\nnegro: cálculo en el ESP32", fontsize=9, halign="left"))
        guardar(d, "fig7_interaccion_agente_hardware")


if __name__ == "__main__":
    verificar_netlist()
    fig_arquitectura()
    fig_alimentacion()
    fig_divisor()
    fig_led()
    fig_completo()
    fig_firmware()
    fig_interaccion()
    verificar_geometria()
    print(f"Geometría verificada ({len(CONEXIONES)} componentes). Netlist verificada. Figuras en", SALIDA.relative_to(RAIZ))
    for red, ts in NETLIST.items():
        print(f"  {red:14s} {', '.join(ts)}")
