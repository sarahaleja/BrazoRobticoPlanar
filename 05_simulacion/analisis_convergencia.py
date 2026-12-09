
from pathlib import Path
from datetime import datetime

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from entorno_experimental import EntornoExperimental


# ============================================================
# 1. CONFIGURACION
# ============================================================

ROOT = Path(__file__).resolve().parents[1]

SENSIBILIDAD = (
    ROOT / "07_validacion" / "resultados"
    / "sensibilidad_hiperparametros"
    / "20261208_190253_985632"
)

ID_EXPERIMENTO = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

OUT = (
    ROOT / "07_validacion" / "resultados"
    / "analisis_convergencia"
    / ID_EXPERIMENTO
)

GRAFICAS = OUT / "graficas"

OBJETIVOS = ["P1", "P2", "P3"]

SEMILLAS = [42, 123, 456, 789, 2026]

CONFIGURACIONES = {
    500: "N1",
    1000: "BASE",
    2000: "N2"
}

COMPARACIONES = [
    (500, 1000),
    (1000, 2000),
    (500, 2000)
]

TOLERANCIA = 1e-6

plt.rcParams.update({
    "font.size": 11,
    "figure.dpi": 120,
    "savefig.dpi": 300,
    "axes.grid": True,
    "grid.alpha": 0.25
})


# ============================================================
# 2. CARGAR TABLAS Q
# ============================================================

def cargar_tabla(objetivo, semilla, episodios):

    configuracion = CONFIGURACIONES[episodios]

    ruta = (
        SENSIBILIDAD
        / "ejecuciones"
        / objetivo
        / configuracion
        / f"semilla_{semilla}"
        / "tabla_Q.npy"
    )

    if not ruta.exists():
        raise FileNotFoundError(
            f"No se encontro la tabla Q: {ruta}"
        )

    Q = np.load(ruta)

    if Q.shape != (25, 4):
        raise ValueError(
            f"Dimension incorrecta: {Q.shape}"
        )

    if not np.isfinite(Q).all():
        raise ValueError(
            f"Valores invalidos en {ruta}"
        )

    return Q


# ============================================================
# 3. COMPARACION NUMERICA
# ============================================================

def comparar_tablas(
    Q1,
    Q2,
    estados_no_terminales
):

    diferencia = Q2 - Q1

    diferencia_abs = np.abs(diferencia)

    # Norma infinito
    error_maximo = np.max(diferencia_abs)

    # Error absoluto medio
    mae = np.mean(diferencia_abs)

    # Error cuadratico medio
    rmse = np.sqrt(
        np.mean(diferencia ** 2)
    )

    # Norma de Frobenius
    frobenius = np.linalg.norm(
        diferencia,
        ord="fro"
    )

    # Error relativo respecto a la tabla inicial
    norma_inicial = np.linalg.norm(
        Q1,
        ord="fro"
    )

    error_relativo = (
        100 * frobenius / norma_inicial
        if norma_inicial > 0
        else np.nan
    )

    # Comparacion de valores V(s) = max Q(s,a)
    V1 = np.max(Q1, axis=1)
    V2 = np.max(Q2, axis=1)

    error_v = np.max(
        np.abs(V2 - V1)
    )

    # Comparacion de politicas greedy
    politica1 = np.argmax(Q1, axis=1)
    politica2 = np.argmax(Q2, axis=1)

    estados = np.asarray(
        estados_no_terminales,
        dtype=int
    )

    cambios = (
        politica1[estados]
        != politica2[estados]
    )

    estados_modificados = estados[cambios]

    coincidencia = (
        100 * np.mean(~cambios)
    )

    return {
        "error_maximo": float(error_maximo),
        "mae": float(mae),
        "rmse": float(rmse),
        "norma_frobenius": float(frobenius),
        "error_relativo_pct": float(error_relativo),
        "error_maximo_V": float(error_v),

        "valores_Q_modificados": int(
            np.sum(diferencia_abs > TOLERANCIA)
        ),

        "estados_evaluados": len(estados),

        "acciones_greedy_modificadas": int(
            np.sum(cambios)
        ),

        "coincidencia_politica_pct":
            float(coincidencia),

        "politica_identica": int(
            not np.any(cambios)
        ),

        "estados_modificados": ",".join(
            map(str, estados_modificados)
        ),

        "estabilidad_numerica_tolerancia": int(
            error_maximo <= TOLERANCIA
        )
    }


# ============================================================
# 4. DETALLE POR ESTADO Y ACCION
# ============================================================

def detalle_diferencias(
    objetivo,
    semilla,
    N1,
    N2,
    Q1,
    Q2,
    terminales
):

    registros = []

    politica1 = np.argmax(Q1, axis=1)
    politica2 = np.argmax(Q2, axis=1)

    for estado in range(25):

        for accion in range(4):

            registros.append({
                "objetivo": objetivo,
                "semilla": semilla,
                "episodios_inicial": N1,
                "episodios_final": N2,
                "estado": estado,
                "accion": accion,
                "terminal": int(
                    estado in terminales
                ),
                "Q_inicial": Q1[estado, accion],
                "Q_final": Q2[estado, accion],

                "diferencia": (
                    Q2[estado, accion]
                    - Q1[estado, accion]
                ),

                "diferencia_absoluta": abs(
                    Q2[estado, accion]
                    - Q1[estado, accion]
                ),

                "greedy_inicial": (
                    politica1[estado]
                    if estado not in terminales
                    else -1
                ),

                "greedy_final": (
                    politica2[estado]
                    if estado not in terminales
                    else -1
                )
            })

    return registros


# ============================================================
# 5. ESTADISTICAS ENTRE SEMILLAS
# ============================================================

def calcular_estadisticas(df):

    metricas = [
        "error_maximo",
        "mae",
        "rmse",
        "norma_frobenius",
        "error_relativo_pct",
        "error_maximo_V",
        "valores_Q_modificados",
        "acciones_greedy_modificadas",
        "coincidencia_politica_pct",
        "politica_identica"
    ]

    resumen = (
        df.groupby([
            "objetivo",
            "comparacion"
        ])[metricas]
        .agg([
            "mean",
            "std",
            "min",
            "max"
        ])
    )

    resumen.columns = [
        f"{metrica}_{estadistico}"
        for metrica, estadistico
        in resumen.columns
    ]

    resumen = resumen.reset_index()

    resumen.to_csv(
        OUT / "estadisticas_convergencia.csv",
        index=False
    )

    return resumen


# ============================================================
# 6. GRAFICAS COMPARATIVAS
# ============================================================

def graficar_metricas(resumen):

    metricas = [
        (
            "error_maximo",
            "Diferencia maxima de Q"
        ),
        (
            "rmse",
            "Error cuadratico medio (RMSE)"
        ),
        (
            "error_relativo_pct",
            "Diferencia relativa (%)"
        ),
        (
            "coincidencia_politica_pct",
            "Coincidencia de politica greedy (%)"
        ),
        (
            "error_maximo_V",
            "Diferencia maxima de V(s)"
        )
    ]

    orden = [
        "500-1000",
        "1000-2000",
        "500-2000"
    ]

    x = np.arange(len(orden))
    ancho = 0.24

    for metrica, etiqueta in metricas:

        fig, ax = plt.subplots(
            figsize=(9, 5)
        )

        for i, objetivo in enumerate(OBJETIVOS):

            datos = resumen[
                resumen["objetivo"] == objetivo
            ].set_index(
                "comparacion"
            ).reindex(orden)

            ax.bar(
                x + (i - 1) * ancho,
                datos[f"{metrica}_mean"],
                ancho,
                yerr=datos[f"{metrica}_std"],
                capsize=4,
                label=objetivo
            )

        ax.set_xticks(x)
        ax.set_xticklabels(orden)

        ax.set_xlabel(
            "Comparacion entre episodios"
        )

        ax.set_ylabel(etiqueta)

        ax.set_title(
            f"Estabilizacion de Q-Learning: {etiqueta}"
        )

        ax.legend()
        ax.grid(axis="x", visible=False)

        fig.tight_layout()

        fig.savefig(
            GRAFICAS / f"{metrica}.png"
        )

        plt.close(fig)


# ============================================================
# 7. MAPAS DE DIFERENCIAS ENTRE TABLAS Q
# ============================================================

def graficar_diferencias(
    objetivo,
    semilla,
    tablas
):

    for N1, N2 in COMPARACIONES:

        diferencia = np.abs(
            tablas[N2] - tablas[N1]
        )

        # Mayor diferencia entre las cuatro acciones
        # de cada estado.
        matriz = diferencia.max(
            axis=1
        ).reshape(5, 5)

        fig, ax = plt.subplots(
            figsize=(7, 6)
        )

        imagen = ax.imshow(
            matriz,
            cmap="magma",
            vmin=0,
            vmax=max(
                float(matriz.max()),
                1e-12
            )
        )

        for i in range(5):

            for j in range(5):

                valor = matriz[i, j]

                ax.text(
                    j,
                    i,
                    f"{valor:.3e}",
                    ha="center",
                    va="center",
                    fontsize=9,
                    color=(
                        "black"
                        if valor > matriz.max() * 0.7
                        else "white"
                    )
                )

        ax.set_xticks(range(5))
        ax.set_yticks(range(5))

        ax.set_xlabel("Indice angular servo 2")
        ax.set_ylabel("Indice angular servo 1")

        ax.set_title(
            f"{objetivo} - Semilla {semilla}\n"
            f"Diferencias Q: {N1} vs {N2} episodios"
        )

        ax.grid(False)

        fig.colorbar(
            imagen,
            ax=ax,
            label="Maximo |Delta Q| por estado"
        )

        fig.tight_layout()

        fig.savefig(
            GRAFICAS /
            f"{objetivo}_{semilla}_{N1}_{N2}.png"
        )

        plt.close(fig)


# ============================================================
# 8. EJECUCION PRINCIPAL
# ============================================================

def main():

    if not SENSIBILIDAD.exists():

        raise FileNotFoundError(
            f"No existe el experimento: {SENSIBILIDAD}"
        )

    OUT.mkdir(
        parents=True,
        exist_ok=False
    )

    GRAFICAS.mkdir()

    registros = []
    detalles = []

    print("=" * 65)
    print("ANALISIS DE CONVERGENCIA DE Q-LEARNING")
    print("=" * 65)

    print("Experimento de origen:")
    print(SENSIBILIDAD)

    for objetivo in OBJETIVOS:

        env = EntornoExperimental(objetivo)

        try:

            for semilla in SEMILLAS:

                tablas = {
                    N: cargar_tabla(
                        objetivo,
                        semilla,
                        N
                    )
                    for N in CONFIGURACIONES
                }

                for N1, N2 in COMPARACIONES:

                    resultado = comparar_tablas(
                        tablas[N1],
                        tablas[N2],
                        env.estados_iniciales
                    )

                    registros.append({
                        "objetivo": objetivo,
                        "semilla": semilla,
                        "comparacion": f"{N1}-{N2}",
                        "episodios_inicial": N1,
                        "episodios_final": N2,
                        **resultado
                    })

                    detalles.extend(
                        detalle_diferencias(
                            objetivo,
                            semilla,
                            N1,
                            N2,
                            tablas[N1],
                            tablas[N2],
                            env.terminales
                        )
                    )

                    print(
                        f"{objetivo} | "
                        f"semilla={semilla} | "
                        f"{N1}-{N2} | "
                        f"Emax="
                        f"{resultado['error_maximo']:.6e} | "
                        f"RMSE="
                        f"{resultado['rmse']:.6e} | "
                        f"Politica="
                        f"{resultado['coincidencia_politica_pct']:.2f}%"
                    )

                # Mapas detallados para la semilla
                # original del entrenamiento.
                if semilla == 42:

                    graficar_diferencias(
                        objetivo,
                        semilla,
                        tablas
                    )

        finally:

            env.close()

    df = pd.DataFrame(registros)

    df.to_csv(
        OUT / "comparaciones_individuales.csv",
        index=False
    )

    pd.DataFrame(detalles).to_csv(
        OUT / "diferencias_estado_accion.csv",
        index=False
    )

    resumen = calcular_estadisticas(df)

    graficar_metricas(resumen)

    # --------------------------------------------------------
    # RESUMEN FINAL
    # --------------------------------------------------------

    columnas = [
        "objetivo",
        "comparacion",
        "error_maximo_mean",
        "rmse_mean",
        "error_relativo_pct_mean",
        "coincidencia_politica_pct_mean"
    ]

    print("\n" + "=" * 65)
    print("RESUMEN ESTADISTICO")
    print("=" * 65)

    print(
        resumen[columnas]
        .round(8)
        .to_string(index=False)
    )

    print("\n" + "=" * 65)
    print("ESTABILIDAD DE LA POLITICA")
    print("=" * 65)

    print(
        "Comparaciones realizadas:",
        len(df)
    )

    print(
        "Politicas identicas:",
        df["politica_identica"].sum(),
        "/",
        len(df)
    )

    print(
        "Coincidencia promedio:",
        round(
            df["coincidencia_politica_pct"].mean(),
            4
        ),
        "%"
    )

    print(
        "Total de acciones greedy modificadas:",
        df["acciones_greedy_modificadas"].sum()
    )

    print(
        "Comparaciones con diferencia maxima <= ",
        TOLERANCIA,
        ":",
        df["estabilidad_numerica_tolerancia"].sum(),
        "/",
        len(df)
    )

    print("\n" + "=" * 65)
    print("ANALISIS FINALIZADO")
    print("=" * 65)

    print("Resultados guardados en:")
    print(OUT)


if __name__ == "__main__":
    main()
