
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from entorno_experimental import EntornoExperimental
from q_learning_experimental import (
    tabular_q_learning_control,
    convertir_tabla_q
)


# ============================================================
# 1. CONFIGURACION
# ============================================================

ROOT = Path(__file__).resolve().parents[1]

RESULTADOS = (
    ROOT / "07_validacion" / "resultados"
    / "q_learning_local"
)

GRAFICAS = RESULTADOS / "graficas"

RESULTADOS.mkdir(parents=True, exist_ok=True)
GRAFICAS.mkdir(parents=True, exist_ok=True)

OBJETIVOS = ["P1", "P2", "P3"]

EPISODIOS = 1000
ALPHA = 0.1
GAMMA = 0.99
EPSILON = 0.1
SEMILLA = 42

NOMBRES_ACCIONES = [
    "S1 +5",
    "S1 -5",
    "S2 +5",
    "S2 -5"
]

FLECHAS = ["↓", "↑", "→", "←"]

plt.rcParams.update({
    "font.size": 11,
    "figure.dpi": 120,
    "savefig.dpi": 300,
    "axes.grid": True,
    "grid.alpha": 0.2
})


# ============================================================
# 2. EVALUACION DE LA POLITICA GREEDY
# ============================================================

def evaluar_politica(env, tabla_q):

    resultados = []
    trayectorias = []

    for estado_inicial in env.estados_iniciales:

        estado, info = env.reset(
            options={"estado": estado_inicial}
        )

        terminado = False
        truncado = False

        pasos = 0
        recompensa_total = 0.0

        trayectoria = [estado]

        trayectorias.append({
            "estado_inicial": estado_inicial,
            "paso": 0,
            "estado": estado,
            **info
        })

        while not (terminado or truncado):

            accion = int(np.argmax(tabla_q[estado]))

            estado, recompensa, terminado, truncado, info = (
                env.step(accion)
            )

            pasos += 1
            recompensa_total += recompensa

            trayectoria.append(estado)

            trayectorias.append({
                "estado_inicial": estado_inicial,
                "paso": pasos,
                "estado": estado,
                "accion": accion,
                "recompensa": recompensa,
                **info
            })

        fila, columna = divmod(estado_inicial, 5)

        distancia_minima = min(
            abs(fila - t // 5)
            + abs(columna - t % 5)
            for t in env.terminales
        )

        resultados.append({
            "objetivo": env.objetivo,
            "estado_inicial": estado_inicial,
            "estado_final": estado,
            "exito": int(terminado),
            "pasos": pasos,
            "pasos_minimos_teoricos": distancia_minima,
            "trayectoria_minima": int(
                terminado and pasos == distancia_minima
            ),
            "recompensa_total": recompensa_total,
            "adc_final": info["adc"],
            "trayectoria": " -> ".join(
                map(str, trayectoria)
            )
        })

    return (
        pd.DataFrame(resultados),
        pd.DataFrame(trayectorias)
    )


# ============================================================
# 3. CURVAS DE APRENDIZAJE
# ============================================================

def graficar_aprendizaje(df, objetivo):

    variables = [
        ("recompensa_total", "Recompensa acumulada"),
        ("pasos", "Acciones por episodio"),
        ("exito", "Tasa de exito (%)")
    ]

    for variable, etiqueta in variables:

        valores = df[variable].copy()

        if variable == "exito":
            valores = valores * 100

        promedio = valores.rolling(
            window=50,
            min_periods=1
        ).mean()

        fig, ax = plt.subplots(figsize=(8, 4.5))

        ax.plot(
            df["episodio"],
            valores,
            alpha=0.2,
            linewidth=0.8,
            label="Valor por episodio"
        )

        ax.plot(
            df["episodio"],
            promedio,
            linewidth=2,
            label="Media movil (50 episodios)"
        )

        ax.set_xlabel("Episodio")
        ax.set_ylabel(etiqueta)
        ax.set_title(f"Q-Learning local - {objetivo}")
        ax.legend()

        fig.tight_layout()

        fig.savefig(
            GRAFICAS / f"{objetivo}_{variable}.png"
        )

        plt.close(fig)


# ============================================================
# 4. MAPA DE LA POLITICA APRENDIDA
# ============================================================

def graficar_politica(env, tabla_q):

    fig, ax = plt.subplots(figsize=(7, 6))

    imagen = ax.imshow(
        env.adc,
        cmap="viridis",
        origin="upper",
        vmin=0,
        vmax=4095
    )

    for estado in range(25):

        fila, columna = divmod(estado, 5)

        if estado in env.terminales:
            simbolo = "★"
        else:
            accion = int(np.argmax(tabla_q[estado]))
            simbolo = FLECHAS[accion]

        ax.text(
            columna,
            fila - 0.10,
            simbolo,
            ha="center",
            va="center",
            fontsize=23,
            color="white",
            fontweight="bold"
        )

        ax.text(
            columna,
            fila + 0.30,
            f"s={estado}",
            ha="center",
            fontsize=9,
            color="white"
        )

    ax.set_xticks(range(5))
    ax.set_yticks(range(5))

    ax.set_xticklabels([
        f"{a:.2f}" for a in env.angulos_s2
    ])

    ax.set_yticklabels([
        f"{a:.2f}" for a in env.angulos_s1
    ])

    ax.set_xlabel("Servo 2 (grados)")
    ax.set_ylabel("Servo 1 (grados)")

    ax.set_title(
        f"Politica greedy - {env.objetivo}"
    )

    ax.grid(False)

    fig.colorbar(
        imagen,
        ax=ax,
        label="Lectura ADC"
    )

    fig.tight_layout()

    fig.savefig(
        GRAFICAS / f"{env.objetivo}_politica.png"
    )

    plt.close(fig)


# ============================================================
# 5. MAPA DE VALORES Q
# ============================================================

def graficar_valores_q(env, tabla_q):

    valores = np.max(
        tabla_q,
        axis=1
    ).reshape(5, 5)

    fig, ax = plt.subplots(figsize=(7, 6))

    imagen = ax.imshow(
        valores,
        cmap="viridis",
        origin="upper"
    )

    for i in range(5):
        for j in range(5):

            ax.text(
                j,
                i,
                f"{valores[i, j]:.3f}",
                ha="center",
                va="center",
                color="white"
            )

    ax.set_xticks(range(5))
    ax.set_yticks(range(5))

    ax.set_xticklabels([
        f"{a:.2f}" for a in env.angulos_s2
    ])

    ax.set_yticklabels([
        f"{a:.2f}" for a in env.angulos_s1
    ])

    ax.set_xlabel("Servo 2 (grados)")
    ax.set_ylabel("Servo 1 (grados)")

    ax.set_title(
        f"Maximos valores Q - {env.objetivo}"
    )

    ax.grid(False)

    fig.colorbar(
        imagen,
        ax=ax,
        label="max Q(s,a)"
    )

    fig.tight_layout()

    fig.savefig(
        GRAFICAS / f"{env.objetivo}_valores_Q.png"
    )

    plt.close(fig)


# ============================================================
# 6. GRAFICA DE TRAYECTORIA
# ============================================================

def graficar_trayectoria(env, trayectorias):

    datos = trayectorias[
        trayectorias["estado_inicial"] == 0
    ]

    fig, ax = plt.subplots(figsize=(7, 6))

    imagen = ax.imshow(
        env.adc,
        cmap="viridis",
        origin="upper",
        vmin=0,
        vmax=4095
    )

    estados = datos["estado"].to_numpy()

    filas = estados // 5
    columnas = estados % 5

    ax.plot(
        columnas,
        filas,
        color="white",
        marker="o",
        linewidth=2,
        label="Trayectoria aprendida"
    )

    ax.scatter(
        columnas[0],
        filas[0],
        s=130,
        marker="s",
        label="Inicio"
    )

    ax.scatter(
        columnas[-1],
        filas[-1],
        s=180,
        marker="*",
        label="Estado final"
    )

    ax.set_xticks(range(5))
    ax.set_yticks(range(5))

    ax.set_xticklabels([
        f"{a:.2f}" for a in env.angulos_s2
    ])

    ax.set_yticklabels([
        f"{a:.2f}" for a in env.angulos_s1
    ])

    ax.set_xlabel("Servo 2 (grados)")
    ax.set_ylabel("Servo 1 (grados)")

    ax.set_title(
        f"Trayectoria desde el estado 0 - {env.objetivo}"
    )

    ax.grid(False)
    ax.legend(loc="upper left", bbox_to_anchor=(0, -0.13))

    fig.colorbar(
        imagen,
        ax=ax,
        label="Lectura ADC"
    )

    fig.tight_layout()

    fig.savefig(
        GRAFICAS / f"{env.objetivo}_trayectoria.png",
        bbox_inches="tight"
    )

    plt.close(fig)


# ============================================================
# 7. ENTRENAMIENTO Y EXPORTACION
# ============================================================

def main():

    resumen = []

    for objetivo in OBJETIVOS:

        env = EntornoExperimental(objetivo)

        Q, historial = tabular_q_learning_control(
            env,
            num_episodes=EPISODIOS,
            alpha=ALPHA,
            gamma=GAMMA,
            epsilon=EPSILON,
            seed=SEMILLA
        )

        tabla_q = convertir_tabla_q(Q)

        df = pd.DataFrame(historial)

        df.to_csv(
            RESULTADOS / f"{objetivo}_entrenamiento.csv",
            index=False
        )

        df_q = pd.DataFrame(
            tabla_q,
            columns=NOMBRES_ACCIONES
        )

        df_q.insert(0, "estado", range(25))

        df_q.to_csv(
            RESULTADOS / f"{objetivo}_tabla_Q.csv",
            index=False
        )

        np.save(
            RESULTADOS / f"{objetivo}_tabla_Q.npy",
            tabla_q
        )

        evaluacion, trayectorias = evaluar_politica(
            env,
            tabla_q
        )

        evaluacion.to_csv(
            RESULTADOS / f"{objetivo}_evaluacion.csv",
            index=False
        )

        trayectorias.to_csv(
            RESULTADOS / f"{objetivo}_trayectorias.csv",
            index=False
        )

        graficar_aprendizaje(df, objetivo)
        graficar_politica(env, tabla_q)
        graficar_valores_q(env, tabla_q)
        graficar_trayectoria(env, trayectorias)

        estadisticas = {
            "objetivo": objetivo,
            "episodios": EPISODIOS,
            "exito_entrenamiento_pct":
                df["exito"].mean() * 100,
            "exito_ultimos_100_pct":
                df["exito"].tail(100).mean() * 100,
            "pasos_primeros_100":
                df["pasos"].head(100).mean(),
            "pasos_ultimos_100":
                df["pasos"].tail(100).mean(),
            "estados_evaluados": len(evaluacion),
            "exito_greedy_pct":
                evaluacion["exito"].mean() * 100,
            "pasos_greedy_promedio":
                evaluacion["pasos"].mean(),
            "trayectorias_minimas_pct":
                evaluacion["trayectoria_minima"].mean() * 100,
            "adc_final_promedio":
                evaluacion["adc_final"].mean()
        }

        resumen.append(estadisticas)

        print("\n" + "=" * 55)
        print("RESULTADOS:", objetivo)
        print("=" * 55)

        for clave, valor in estadisticas.items():

            if isinstance(valor, (float, np.floating)):
                print(f"{clave}: {valor:.4f}")
            else:
                print(f"{clave}: {valor}")

        print("\nEvaluacion de la politica:")

        print(
            evaluacion[[
                "estado_inicial",
                "estado_final",
                "pasos",
                "pasos_minimos_teoricos",
                "exito"
            ]].to_string(index=False)
        )

        env.close()

    pd.DataFrame(resumen).to_csv(
        RESULTADOS / "resumen_general.csv",
        index=False
    )

    print("\nPROCESO FINALIZADO")
    print("Resultados guardados en:")
    print(RESULTADOS)


if __name__ == "__main__":
    main()
