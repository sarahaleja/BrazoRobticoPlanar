
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ============================================================
# 1. RUTAS
# ============================================================

ROOT = Path(__file__).resolve().parents[1]

DATA = (
    ROOT / "07_validacion" / "datos_crudos"
    / "caracterizacion_ldr"
)

RESULTADOS = (
    ROOT / "07_validacion" / "resultados"
    / "q_learning_local"
)

OUT = RESULTADOS / "validacion_politica"
GRAFICAS = OUT / "graficas"

OUT.mkdir(parents=True, exist_ok=True)
GRAFICAS.mkdir(parents=True, exist_ok=True)

# ============================================================
# 2. CONFIGURACION
# ============================================================

OBJETIVOS = ["P1", "P2", "P3"]

UMBRALES = {
    "P1": 4000,
    "P2": 3700,
    "P3": 4000
}

MAX_PASOS = 50

# Orden original de las acciones
ACCIONES = {
    0: (1, 0),    # Servo 1 +5 grados
    1: (-1, 0),   # Servo 1 -5 grados
    2: (0, 1),    # Servo 2 +5 grados
    3: (0, -1)    # Servo 2 -5 grados
}

# ============================================================
# 3. CARGAR DATOS EXPERIMENTALES
# ============================================================

def cargar_entorno(objetivo):

    datos = pd.read_csv(
        DATA / "caracterizacion_conjunta.csv"
    )

    datos = datos[datos["objetivo"] == objetivo]

    matriz = datos.pivot(
        index="servo1_deg",
        columns="servo2_deg",
        values="adc"
    ).sort_index().sort_index(axis=1)

    if matriz.shape != (5, 5):
        raise ValueError(
            f"Matriz incorrecta para {objetivo}"
        )

    adc = matriz.to_numpy(dtype=float)

    if not np.isfinite(adc).all():
        raise ValueError("Datos ADC incompletos")

    servo1 = matriz.index.to_numpy()
    servo2 = matriz.columns.to_numpy()

    terminales = np.flatnonzero(
        adc.flatten() >= UMBRALES[objetivo]
    )

    if len(terminales) == 0:
        raise ValueError("No existen estados terminales")

    return adc, servo1, servo2, terminales


# ============================================================
# 4. CONVERSION DE ESTADOS
# ============================================================

def estado_a_indices(estado):
    return divmod(int(estado), 5)


def indices_a_estado(i, j):
    return i * 5 + j


# ============================================================
# 5. TRANSICIONES DEL ENTORNO
# ============================================================

def transicion(estado, accion):

    i, j = estado_a_indices(estado)

    di, dj = ACCIONES[accion]

    nuevo_i = i + di
    nuevo_j = j + dj

    # Permanencia si la accion excede los limites
    if not (0 <= nuevo_i < 5 and 0 <= nuevo_j < 5):
        return estado

    return indices_a_estado(nuevo_i, nuevo_j)


# ============================================================
# 6. DISTANCIA MINIMA TEORICA
# ============================================================

def pasos_minimos(estado, terminales):

    i, j = estado_a_indices(estado)

    distancias = []

    for terminal in terminales:

        it, jt = estado_a_indices(terminal)

        distancia = abs(i - it) + abs(j - jt)

        distancias.append(distancia)

    return min(distancias)


# ============================================================
# 7. EVALUACION GREEDY
# ============================================================

def evaluar_estado(Q, inicial, terminales):

    estado = inicial

    trayectoria = [estado]

    visitados = {estado}

    exito = False
    ciclo = False
    pasos = 0

    for _ in range(MAX_PASOS):

        # Sin exploracion y sin actualizar Q
        accion = int(np.argmax(Q[estado]))

        siguiente = transicion(estado, accion)

        trayectoria.append(siguiente)

        pasos += 1

        if siguiente in terminales:
            exito = True
            break

        if siguiente in visitados:
            ciclo = True
            break

        visitados.add(siguiente)

        estado = siguiente

    minimo = pasos_minimos(inicial, terminales)

    eficiencia = (
        100 * minimo / pasos
        if exito and pasos > 0
        else 0.0
    )

    return {
        "estado_inicial": inicial,
        "estado_final": trayectoria[-1],
        "exito": int(exito),
        "ciclo": int(ciclo),
        "pasos_agente": pasos,
        "pasos_minimos": minimo,
        "pasos_adicionales": (
            pasos - minimo if exito else np.nan
        ),
        "eficiencia_pct": eficiencia,
        "trayectoria_optima": int(
            exito and pasos == minimo
        ),
        "trayectoria": trayectoria
    }


# ============================================================
# 8. MAPA DE EFICIENCIA
# ============================================================

def graficar_eficiencia(
    objetivo, resultados, servo1, servo2, terminales
):

    matriz = np.full((5, 5), np.nan)

    for _, fila in resultados.iterrows():

        i, j = estado_a_indices(
            fila["estado_inicial"]
        )

        matriz[i, j] = fila["eficiencia_pct"]

    fig, ax = plt.subplots(figsize=(8, 7))

    cmap = plt.get_cmap("RdYlGn").copy()
    cmap.set_bad("lightgray")

    imagen = ax.imshow(
        matriz,
        cmap=cmap,
        vmin=0,
        vmax=100
    )

    for i in range(5):
        for j in range(5):

            estado = indices_a_estado(i, j)

            if estado in terminales:
                texto = "T"
            else:
                texto = f"{matriz[i, j]:.1f}%"

            ax.text(
                j, i, texto,
                ha="center",
                va="center",
                fontsize=11
            )

    ax.set_xticks(range(5))
    ax.set_yticks(range(5))

    ax.set_xticklabels(
        [f"{v:.2f}" for v in servo2]
    )

    ax.set_yticklabels(
        [f"{v:.2f}" for v in servo1]
    )

    ax.set_xlabel("Servo 2 (grados)")
    ax.set_ylabel("Servo 1 (grados)")

    ax.set_title(
        f"Eficiencia de la politica greedy - {objetivo}"
    )

    fig.colorbar(
        imagen, ax=ax, label="Eficiencia (%)"
    )

    fig.tight_layout()

    fig.savefig(
        GRAFICAS / f"{objetivo}_eficiencia.png",
        dpi=300
    )

    plt.close(fig)


# ============================================================
# 9. COMPARACION DE ACCIONES
# ============================================================

def graficar_pasos(objetivo, resultados):

    fig, ax = plt.subplots(figsize=(12, 5))

    x = np.arange(len(resultados))
    ancho = 0.38

    ax.bar(
        x - ancho / 2,
        resultados["pasos_minimos"],
        ancho,
        label="Minimo teorico"
    )

    ax.bar(
        x + ancho / 2,
        resultados["pasos_agente"],
        ancho,
        label="Politica greedy"
    )

    ax.set_xticks(x)

    ax.set_xticklabels(
        resultados["estado_inicial"].astype(int)
    )

    ax.set_xlabel("Estado inicial")
    ax.set_ylabel("Numero de acciones")

    ax.set_title(
        f"Comparacion de trayectorias - {objetivo}"
    )

    ax.legend()
    ax.grid(axis="y", alpha=0.25)

    fig.tight_layout()

    fig.savefig(
        GRAFICAS / f"{objetivo}_comparacion_pasos.png",
        dpi=300
    )

    plt.close(fig)


# ============================================================
# 10. VALIDACION EXHAUSTIVA
# ============================================================

def validar_objetivo(objetivo):

    adc, servo1, servo2, terminales = (
        cargar_entorno(objetivo)
    )

    Q = np.load(
        RESULTADOS / f"{objetivo}_tabla_Q.npy"
    )

    if Q.shape != (25, 4):
        raise ValueError(
            f"Dimension incorrecta de Q: {Q.shape}"
        )

    if not np.isfinite(Q).all():
        raise ValueError("Tabla Q con valores invalidos")

    registros = []

    for estado in range(25):

        if estado in terminales:
            continue

        resultado = evaluar_estado(
            Q, estado, terminales
        )

        i, j = estado_a_indices(estado)

        resultado["servo1_inicial"] = servo1[i]
        resultado["servo2_inicial"] = servo2[j]

        resultado["adc_inicial"] = adc[i, j]

        resultado["adc_final"] = adc.flatten()[
            resultado["estado_final"]
        ]

        resultado["trayectoria"] = " -> ".join(
            map(str, resultado["trayectoria"])
        )

        registros.append(resultado)

    df = pd.DataFrame(registros)

    df.to_csv(
        OUT / f"{objetivo}_validacion.csv",
        index=False
    )

    exitosos = df[df["exito"] == 1]

    resumen = {
        "objetivo": objetivo,
        "estados_terminales": len(terminales),
        "estados_evaluados": len(df),
        "exitos": int(df["exito"].sum()),
        "tasa_exito_pct": 100 * df["exito"].mean(),
        "ciclos": int(df["ciclo"].sum()),
        "pasos_promedio": df["pasos_agente"].mean(),
        "pasos_minimos_promedio": df["pasos_minimos"].mean(),
        "eficiencia_promedio_pct": df["eficiencia_pct"].mean(),
        "eficiencia_exitosos_pct": exitosos["eficiencia_pct"].mean(),
        "trayectorias_optimas": int(
            df["trayectoria_optima"].sum()
        ),
        "trayectorias_optimas_pct": (
            100 * df["trayectoria_optima"].mean()
        ),
        "pasos_adicionales_promedio": (
            exitosos["pasos_adicionales"].mean()
        )
    }

    graficar_eficiencia(
        objetivo, df, servo1, servo2, terminales
    )

    graficar_pasos(objetivo, df)

    print("\n" + "=" * 60)
    print(f"VALIDACION GREEDY: {objetivo}")
    print("=" * 60)

    print("Estados terminales:", terminales.tolist())

    for clave, valor in resumen.items():

        if isinstance(valor, (float, np.floating)):
            print(f"{clave}: {valor:.4f}")
        else:
            print(f"{clave}: {valor}")

    print("\nRESULTADOS POR ESTADO:\n")

    print(df[
        [
            "estado_inicial",
            "estado_final",
            "exito",
            "pasos_agente",
            "pasos_minimos",
            "eficiencia_pct",
            "trayectoria"
        ]
    ].to_string(index=False))

    return resumen


# ============================================================
# 11. EJECUCION PRINCIPAL
# ============================================================

def main():

    resumenes = []

    for objetivo in OBJETIVOS:

        resumen = validar_objetivo(objetivo)

        resumenes.append(resumen)

    resumen_general = pd.DataFrame(resumenes)

    resumen_general.to_csv(
        OUT / "resumen_validacion.csv",
        index=False
    )

    print("\n" + "=" * 60)
    print("VALIDACION FINALIZADA")
    print("=" * 60)

    print(resumen_general.to_string(index=False))

    print("\nResultados guardados en:")
    print(OUT)


if __name__ == "__main__":
    main()
