
from pathlib import Path
from datetime import datetime
import json
import hashlib
import platform

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import gymnasium

from entorno_experimental import (
    EntornoExperimental,
    DATA_PATH,
    UMBRALES,
    ADC_MAX,
    COSTO_ACCION,
    RECOMPENSA_TERMINAL,
    PENALIZACION_LIMITE,
    MAX_PASOS
)

from q_learning_experimental import (
    tabular_q_learning_control,
    convertir_tabla_q
)

from validacion_local import evaluar_estado


# ============================================================
# 1. RUTAS Y CONFIGURACION
# ============================================================

ROOT = Path(__file__).resolve().parents[1]

RESULTADOS = (
    ROOT / "07_validacion" / "resultados"
    / "sensibilidad_hiperparametros"
)

# Cada ejecucion tiene una carpeta independiente.
# Esto evita sobrescribir experimentos anteriores.

ID_EXPERIMENTO = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

OUT = RESULTADOS / ID_EXPERIMENTO

GRAFICAS = OUT / "graficas"
EJECUCIONES = OUT / "ejecuciones"

OBJETIVOS = ["P1", "P2", "P3"]

SEMILLAS = [42, 123, 456, 789, 2026]

BASE = {
    "alpha": 0.1,
    "gamma": 0.99,
    "epsilon": 0.1,
    "episodios": 1000
}

VALORES = {
    "alpha": [0.1, 0.3, 0.5],
    "gamma": [0.90, 0.95, 0.99],
    "epsilon": [0.05, 0.10, 0.20],
    "episodios": [500, 1000, 2000]
}

NOMBRES_ACCIONES = [
    "S1 +5",
    "S1 -5",
    "S2 +5",
    "S2 -5"
]

plt.rcParams.update({
    "font.size": 11,
    "figure.dpi": 120,
    "savefig.dpi": 300,
    "axes.grid": True,
    "grid.alpha": 0.25
})


# ============================================================
# 2. GENERACION DE CONFIGURACIONES OFAT
# ============================================================

def generar_configuraciones():

    configuraciones = [{
        "configuracion": "BASE",
        "factor": "referencia",
        **BASE
    }]

    prefijos = {
        "alpha": "A",
        "gamma": "G",
        "epsilon": "E",
        "episodios": "N"
    }

    for factor, valores in VALORES.items():

        contador = 1

        for valor in valores:

            if valor == BASE[factor]:
                continue

            config = BASE.copy()
            config[factor] = valor

            configuraciones.append({
                "configuracion":
                    f"{prefijos[factor]}{contador}",
                "factor": factor,
                **config
            })

            contador += 1

    return configuraciones


# ============================================================
# 3. TRAZABILIDAD DEL EXPERIMENTO
# ============================================================

def calcular_hash(ruta):

    return hashlib.sha256(
        Path(ruta).read_bytes()
    ).hexdigest()


def guardar_metadatos(configuraciones):

    archivos = [
        Path(__file__),
        Path(__file__).parent / "entorno_experimental.py",
        Path(__file__).parent / "q_learning_experimental.py",
        Path(__file__).parent / "validacion_local.py",
        DATA_PATH
    ]

    metadatos = {
        "experimento": ID_EXPERIMENTO,
        "fecha": datetime.now().isoformat(),
        "metodo": "OFAT",
        "algoritmo": "Q-Learning tabular",
        "objetivos": OBJETIVOS,
        "semillas": SEMILLAS,
        "configuracion_base": BASE,
        "configuraciones": configuraciones,
        "entorno": {
            "estados_por_objetivo": 25,
            "acciones": 4,
            "delta_angular_deg": 5,
            "adc_max": ADC_MAX,
            "umbrales": UMBRALES,
            "costo_accion": COSTO_ACCION,
            "recompensa_terminal": RECOMPENSA_TERMINAL,
            "penalizacion_limite": PENALIZACION_LIMITE,
            "max_pasos": MAX_PASOS
        },
        "evaluacion": {
            "politica": "greedy",
            "epsilon": 0,
            "actualizacion_Q": False,
            "empates": "np.argmax",
            "eficiencia_fallo_pct": 0
        },
        "versiones": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "gymnasium": gymnasium.__version__
        },
        "sha256": {
            str(ruta.relative_to(ROOT)):
                calcular_hash(ruta)
            for ruta in archivos
        }
    }

    with open(
        OUT / "metadatos_experimento.json",
        "w",
        encoding="utf-8"
    ) as archivo:

        json.dump(
            metadatos,
            archivo,
            indent=4,
            ensure_ascii=False
        )

    pd.DataFrame(configuraciones).to_csv(
        OUT / "configuraciones.csv",
        index=False
    )


# ============================================================
# 4. VALIDACION GREEDY
# ============================================================

def evaluar_politica(env, tabla_q):

    registros = []

    for estado in env.estados_iniciales:

        resultado = evaluar_estado(
            tabla_q,
            estado,
            env.terminales
        )

        i, j = divmod(estado, 5)

        resultado["servo1_inicial"] = (
            env.angulos_s1[i]
        )

        resultado["servo2_inicial"] = (
            env.angulos_s2[j]
        )

        resultado["adc_inicial"] = env.adc[i, j]

        resultado["adc_final"] = env.adc.flatten()[
            resultado["estado_final"]
        ]

        resultado["trayectoria"] = " -> ".join(
            map(str, resultado["trayectoria"])
        )

        registros.append(resultado)

    return pd.DataFrame(registros)


# ============================================================
# 5. ENTRENAMIENTO INDIVIDUAL
# ============================================================

def ejecutar_experimento(objetivo, config, semilla):

    carpeta = (
        EJECUCIONES
        / objetivo
        / config["configuracion"]
        / f"semilla_{semilla}"
    )

    carpeta.mkdir(parents=True, exist_ok=True)

    env = EntornoExperimental(objetivo)

    try:

        # Se reutiliza el algoritmo original.
        # Cada entrenamiento comienza con una tabla Q nueva.

        Q, historial = tabular_q_learning_control(
            env,
            num_episodes=config["episodios"],
            alpha=config["alpha"],
            gamma=config["gamma"],
            epsilon=config["epsilon"],
            seed=semilla
        )

        tabla_q = convertir_tabla_q(Q)

        if tabla_q.shape != (25, 4):
            raise ValueError("Dimension incorrecta de Q")

        if not np.isfinite(tabla_q).all():
            raise ValueError("Tabla Q con valores invalidos")

        entrenamiento = pd.DataFrame(historial)

        evaluacion = evaluar_politica(
            env,
            tabla_q
        )

        # ----------------------------------------------------
        # Guardar historial completo
        # ----------------------------------------------------

        entrenamiento.to_csv(
            carpeta / "entrenamiento.csv",
            index=False
        )

        # ----------------------------------------------------
        # Guardar tabla Q
        # ----------------------------------------------------

        np.save(
            carpeta / "tabla_Q.npy",
            tabla_q
        )

        df_q = pd.DataFrame(
            tabla_q,
            columns=NOMBRES_ACCIONES
        )

        df_q.insert(0, "estado", range(25))

        df_q.to_csv(
            carpeta / "tabla_Q.csv",
            index=False
        )

        # ----------------------------------------------------
        # Guardar evaluacion exhaustiva
        # ----------------------------------------------------

        evaluacion.to_csv(
            carpeta / "evaluacion_greedy.csv",
            index=False
        )

        exitosos = evaluacion[
            evaluacion["exito"] == 1
        ]

        ultimos = entrenamiento.tail(100)

        # ----------------------------------------------------
        # Comparacion con la linea base original
        # ----------------------------------------------------

        error_q_base = np.nan

        if (
            config["configuracion"] == "BASE"
            and semilla == 42
        ):

            ruta_base = (
                ROOT / "07_validacion" / "resultados"
                / "q_learning_local"
                / f"{objetivo}_tabla_Q.npy"
            )

            if ruta_base.exists():

                q_base = np.load(ruta_base)

                error_q_base = float(
                    np.max(np.abs(tabla_q - q_base))
                )

        # ----------------------------------------------------
        # Metricas individuales
        # ----------------------------------------------------

        resumen = {
            "objetivo": objetivo,
            **config,
            "semilla": semilla,

            "exito_entrenamiento_pct":
                entrenamiento["exito"].mean() * 100,

            "exito_ultimos_100_pct":
                ultimos["exito"].mean() * 100,

            "recompensa_promedio":
                entrenamiento["recompensa_total"].mean(),

            "recompensa_ultimos_100":
                ultimos["recompensa_total"].mean(),

            "pasos_entrenamiento_promedio":
                entrenamiento["pasos"].mean(),

            "pasos_primeros_100":
                entrenamiento["pasos"].head(100).mean(),

            "pasos_ultimos_100":
                ultimos["pasos"].mean(),

            "acciones_invalidas_promedio":
                entrenamiento["acciones_invalidas"].mean(),

            "estados_evaluados":
                len(evaluacion),

            "exitos_greedy":
                int(evaluacion["exito"].sum()),

            "exito_greedy_pct":
                evaluacion["exito"].mean() * 100,

            "eficiencia_pct":
                evaluacion["eficiencia_pct"].mean(),

            "trayectorias_minimas_pct":
                evaluacion["trayectoria_optima"].mean() * 100,

            "pasos_greedy_promedio":
                evaluacion["pasos_agente"].mean(),

            "pasos_greedy_exitosos":
                exitosos["pasos_agente"].mean(),

            "pasos_adicionales_promedio":
                exitosos["pasos_adicionales"].mean(),

            "ciclos":
                int(evaluacion["ciclo"].sum()),

            "adc_final_exitosos":
                exitosos["adc_final"].mean(),

            "error_max_Q_base":
                error_q_base
        }

        pd.DataFrame([resumen]).to_csv(
            carpeta / "resumen.csv",
            index=False
        )

        return resumen

    finally:

        env.close()


# ============================================================
# 6. ESTADISTICAS ENTRE SEMILLAS
# ============================================================

def calcular_estadisticas(resultados):

    grupos = [
        "objetivo",
        "configuracion",
        "factor",
        "alpha",
        "gamma",
        "epsilon",
        "episodios"
    ]

    metricas = [
        "exito_entrenamiento_pct",
        "exito_ultimos_100_pct",
        "recompensa_promedio",
        "recompensa_ultimos_100",
        "pasos_entrenamiento_promedio",
        "pasos_primeros_100",
        "pasos_ultimos_100",
        "acciones_invalidas_promedio",
        "exito_greedy_pct",
        "eficiencia_pct",
        "trayectorias_minimas_pct",
        "pasos_greedy_promedio",
        "pasos_greedy_exitosos",
        "pasos_adicionales_promedio",
        "ciclos",
        "adc_final_exitosos"
    ]

    resumen = (
        resultados.groupby(grupos)[metricas]
        .agg(["mean", "std", "min", "max"])
    )

    resumen.columns = [
        f"{metrica}_{estadistico}"
        for metrica, estadistico in resumen.columns
    ]

    resumen = resumen.reset_index()

    resumen.to_csv(
        OUT / "estadisticas_por_configuracion.csv",
        index=False
    )

    return resumen


# ============================================================
# 7. COMPARACION CON LA CONFIGURACION BASE
# ============================================================

def comparar_base(resumen):

    metricas = [
        "exito_greedy_pct_mean",
        "eficiencia_pct_mean",
        "trayectorias_minimas_pct_mean",
        "pasos_greedy_exitosos_mean",
        "recompensa_ultimos_100_mean"
    ]

    comparacion = resumen.copy()

    for metrica in metricas:

        base = resumen[
            resumen["configuracion"] == "BASE"
        ].set_index("objetivo")[metrica]

        comparacion[f"delta_{metrica}"] = (
            comparacion[metrica]
            - comparacion["objetivo"].map(base)
        )

    comparacion.to_csv(
        OUT / "comparacion_linea_base.csv",
        index=False
    )

    return comparacion


# ============================================================
# 8. GRAFICAS DE SENSIBILIDAD
# ============================================================

def graficar_sensibilidad(resumen):

    metricas = [
        (
            "exito_greedy_pct",
            "Tasa de exito greedy (%)"
        ),
        (
            "eficiencia_pct",
            "Eficiencia promedio (%)"
        ),
        (
            "trayectorias_minimas_pct",
            "Trayectorias minimas (%)"
        ),
        (
            "pasos_greedy_exitosos",
            "Acciones promedio en trayectorias exitosas"
        ),
        (
            "recompensa_ultimos_100",
            "Recompensa media ultimos 100 episodios"
        )
    ]

    etiquetas = {
        "alpha": "Tasa de aprendizaje (alpha)",
        "gamma": "Factor de descuento (gamma)",
        "epsilon": "Exploracion (epsilon)",
        "episodios": "Numero de episodios"
    }

    for factor in VALORES:

        datos_factor = resumen[
            (resumen["factor"] == factor)
            | (resumen["configuracion"] == "BASE")
        ]

        for metrica, etiqueta in metricas:

            fig, ax = plt.subplots(figsize=(8, 5))

            for objetivo in OBJETIVOS:

                datos = datos_factor[
                    datos_factor["objetivo"] == objetivo
                ].sort_values(factor)

                ax.errorbar(
                    datos[factor],
                    datos[f"{metrica}_mean"],
                    yerr=datos[f"{metrica}_std"],
                    marker="o",
                    linewidth=1.8,
                    capsize=5,
                    label=objetivo
                )

            ax.axvline(
                BASE[factor],
                linestyle="--",
                color="gray",
                alpha=0.7,
                label="Valor de referencia"
            )

            ax.set_xticks(
                sorted(VALORES[factor])
            )

            ax.set_xlabel(etiquetas[factor])
            ax.set_ylabel(etiqueta)

            ax.set_title(
                f"Sensibilidad de Q-Learning: {factor}"
            )

            ax.legend()

            fig.tight_layout()

            fig.savefig(
                GRAFICAS / f"{factor}_{metrica}.png"
            )

            plt.close(fig)


# ============================================================
# 9. MAPAS COMPARATIVOS
# ============================================================

def graficar_mapa(resumen, metrica, titulo):

    orden = [
        "BASE", "A1", "A2", "G1", "G2",
        "E1", "E2", "N1", "N2"
    ]

    matriz = resumen.pivot(
        index="objetivo",
        columns="configuracion",
        values=f"{metrica}_mean"
    ).reindex(
        index=OBJETIVOS,
        columns=orden
    )

    fig, ax = plt.subplots(figsize=(12, 4))

    imagen = ax.imshow(
        matriz.to_numpy(),
        cmap="viridis",
        vmin=0,
        vmax=100,
        aspect="auto"
    )

    for i in range(len(OBJETIVOS)):
        for j in range(len(orden)):

            valor = matriz.iloc[i, j]

            ax.text(
                j,
                i,
                f"{valor:.1f}%",
                ha="center",
                va="center",
                color="black" if valor > 70 else "white"
            )

    ax.set_xticks(range(len(orden)))
    ax.set_xticklabels(orden)

    ax.set_yticks(range(len(OBJETIVOS)))
    ax.set_yticklabels(OBJETIVOS)

    ax.set_xlabel("Configuracion experimental")
    ax.set_ylabel("Objetivo")
    ax.set_title(titulo)

    ax.grid(False)

    fig.colorbar(
        imagen,
        ax=ax,
        label="Porcentaje (%)"
    )

    fig.tight_layout()

    fig.savefig(
        GRAFICAS / f"mapa_{metrica}.png"
    )

    plt.close(fig)


# ============================================================
# 10. CLASIFICACION DE CONFIGURACIONES
# ============================================================

def clasificar_configuraciones(resumen):

    ranking = resumen.sort_values(
        by=[
            "objetivo",
            "exito_greedy_pct_min",
            "exito_greedy_pct_mean",
            "eficiencia_pct_mean",
            "trayectorias_minimas_pct_mean",
            "eficiencia_pct_std",
            "episodios"
        ],
        ascending=[
            True,
            False,
            False,
            False,
            False,
            True,
            True
        ]
    ).copy()

    ranking["posicion"] = (
        ranking.groupby("objetivo").cumcount() + 1
    )

    ranking.to_csv(
        OUT / "ranking_configuraciones.csv",
        index=False
    )

    mejores = ranking[
        ranking["posicion"] == 1
    ]

    mejores.to_csv(
        OUT / "mejores_configuraciones.csv",
        index=False
    )

    return mejores


# ============================================================
# 11. EJECUCION PRINCIPAL
# ============================================================

def main():

    OUT.mkdir(parents=True, exist_ok=False)

    GRAFICAS.mkdir()
    EJECUCIONES.mkdir()

    configuraciones = generar_configuraciones()

    guardar_metadatos(configuraciones)

    total = (
        len(configuraciones)
        * len(OBJETIVOS)
        * len(SEMILLAS)
    )

    total_episodios = (
        sum(c["episodios"] for c in configuraciones)
        * len(OBJETIVOS)
        * len(SEMILLAS)
    )

    print("=" * 65)
    print("ANALISIS DE SENSIBILIDAD DE Q-LEARNING")
    print("=" * 65)

    print("Configuraciones:", len(configuraciones))
    print("Entrenamientos:", total)
    print("Episodios totales:", total_episodios)

    registros = []
    contador = 0

    for objetivo in OBJETIVOS:

        for config in configuraciones:

            for semilla in SEMILLAS:

                contador += 1

                resultado = ejecutar_experimento(
                    objetivo,
                    config,
                    semilla
                )

                registros.append(resultado)

                # Guardado progresivo.
                # Conserva los resultados si se interrumpe
                # el experimento.

                pd.DataFrame(registros).to_csv(
                    OUT / "resultados_individuales.csv",
                    index=False
                )

                print(
                    f"[{contador:03d}/{total}] "
                    f"{objetivo} | "
                    f"{config['configuracion']} | "
                    f"semilla={semilla} | "
                    f"exito="
                    f"{resultado['exito_greedy_pct']:.2f}% | "
                    f"eficiencia="
                    f"{resultado['eficiencia_pct']:.2f}% | "
                    f"ciclos={resultado['ciclos']}"
                )

    resultados = pd.DataFrame(registros)

    resumen = calcular_estadisticas(resultados)

    comparar_base(resumen)

    graficar_sensibilidad(resumen)

    graficar_mapa(
        resumen,
        "eficiencia_pct",
        "Eficiencia promedio entre configuraciones"
    )

    graficar_mapa(
        resumen,
        "exito_greedy_pct",
        "Tasa de exito greedy"
    )

    graficar_mapa(
        resumen,
        "trayectorias_minimas_pct",
        "Porcentaje de trayectorias minimas"
    )

    mejores = clasificar_configuraciones(resumen)

    # --------------------------------------------------------
    # Verificacion de reproducibilidad de la linea base
    # --------------------------------------------------------

    print("\n" + "=" * 65)
    print("REPRODUCIBILIDAD DE LA LINEA BASE")
    print("=" * 65)

    reproducibilidad = resultados[
        (resultados["configuracion"] == "BASE")
        & (resultados["semilla"] == 42)
    ]

    print(
        reproducibilidad[[
            "objetivo",
            "error_max_Q_base",
            "exito_greedy_pct",
            "eficiencia_pct"
        ]].to_string(index=False)
    )

    print("\n" + "=" * 65)
    print("MEJORES CONFIGURACIONES OBSERVADAS")
    print("=" * 65)

    columnas = [
        "objetivo",
        "configuracion",
        "alpha",
        "gamma",
        "epsilon",
        "episodios",
        "exito_greedy_pct_mean",
        "eficiencia_pct_mean",
        "eficiencia_pct_std",
        "trayectorias_minimas_pct_mean"
    ]

    print(
        mejores[columnas].round(4).to_string(
            index=False
        )
    )

    print("\n" + "=" * 65)
    print("EXPERIMENTO FINALIZADO")
    print("=" * 65)

    print("Entrenamientos realizados:", len(resultados))

    print(
        "Pruebas greedy:",
        resultados["estados_evaluados"].sum()
    )

    print(
        "Total de ciclos:",
        resultados["ciclos"].sum()
    )

    print("\nResultados guardados en:")
    print(OUT)


if __name__ == "__main__":
    main()
