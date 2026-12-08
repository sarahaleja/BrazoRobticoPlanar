
from pathlib import Path

import gymnasium as gym
from gymnasium import spaces
import numpy as np
import pandas as pd


# ============================================================
# 1. PARAMETROS DEL ENTORNO
# ============================================================

ROOT = Path(__file__).resolve().parents[1]

DATA_PATH = (
    ROOT / "07_validacion" / "datos_crudos"
    / "caracterizacion_ldr" / "caracterizacion_conjunta.csv"
)

ADC_MAX = 4095.0

UMBRALES = {
    "P1": 4000.0,
    "P2": 3700.0,
    "P3": 4000.0,
}

COSTO_ACCION = 0.01
RECOMPENSA_TERMINAL = 1.0
PENALIZACION_LIMITE = 1.0
MAX_PASOS = 50

ACCIONES = {
    0: (1, 0),    # Servo 1: +5 grados
    1: (-1, 0),   # Servo 1: -5 grados
    2: (0, 1),    # Servo 2: +5 grados
    3: (0, -1),   # Servo 2: -5 grados
}


# ============================================================
# 2. ENTORNO EXPERIMENTAL
# ============================================================

class EntornoExperimental(gym.Env):

    def __init__(self, objetivo="P1"):
        super().__init__()

        if objetivo not in UMBRALES:
            raise ValueError("Objetivo no valido")

        self.objetivo = objetivo
        self.umbral = UMBRALES[objetivo]

        datos = pd.read_csv(DATA_PATH)

        datos = datos[
            datos["objetivo"] == objetivo
        ]

        matriz = datos.pivot(
            index="servo1_deg",
            columns="servo2_deg",
            values="adc"
        ).sort_index().sort_index(axis=1)

        self.angulos_s1 = matriz.index.to_numpy()
        self.angulos_s2 = matriz.columns.to_numpy()
        self.adc = matriz.to_numpy(dtype=float)

        if self.adc.shape != (5, 5):
            raise ValueError("La matriz debe ser de 5 x 5")

        if not np.isfinite(self.adc).all():
            raise ValueError("La matriz contiene datos invalidos")

        self.action_space = spaces.Discrete(4)
        self.observation_space = spaces.Discrete(25)

        self.fila = 0
        self.columna = 0
        self.pasos = 0
        self.finalizado = False

        # Estados terminales determinados por el ADC
        self.terminales = [
            i * 5 + j
            for i in range(5)
            for j in range(5)
            if self.adc[i, j] >= self.umbral
        ]

        if not self.terminales:
            raise ValueError("No existen estados terminales")

        self.estados_iniciales = [
            s for s in range(25)
            if s not in self.terminales
        ]

    # --------------------------------------------------------
    # Representacion del estado
    # --------------------------------------------------------

    def estado(self):
        return self.fila * 5 + self.columna

    def informacion(self):
        return {
            "objetivo": self.objetivo,
            "servo1_deg": float(
                self.angulos_s1[self.fila]
            ),
            "servo2_deg": float(
                self.angulos_s2[self.columna]
            ),
            "adc": float(
                self.adc[self.fila, self.columna]
            ),
            "pasos": self.pasos,
        }

    # --------------------------------------------------------
    # Inicializacion del episodio
    # --------------------------------------------------------

    def reset(self, seed=None, options=None):

        super().reset(seed=seed)

        if options is not None and "estado" in options:
            estado = int(options["estado"])

            if estado not in self.estados_iniciales:
                raise ValueError("Estado inicial no valido")
        else:
            estado = int(
                self.np_random.choice(
                    self.estados_iniciales
                )
            )

        self.fila, self.columna = divmod(estado, 5)

        self.pasos = 0
        self.finalizado = False

        return self.estado(), self.informacion()

    # --------------------------------------------------------
    # Transicion y funcion de recompensa
    # --------------------------------------------------------

    def step(self, accion):

        if self.finalizado:
            raise RuntimeError("Debe reiniciar el episodio")

        if not self.action_space.contains(accion):
            raise ValueError("Accion no valida")

        self.pasos += 1

        adc_anterior = self.adc[
            self.fila, self.columna
        ]

        di, dj = ACCIONES[accion]

        nueva_fila = self.fila + di
        nueva_columna = self.columna + dj

        accion_invalida = not (
            0 <= nueva_fila < 5
            and 0 <= nueva_columna < 5
        )

        terminado = False

        if accion_invalida:

            # El estado permanece sin cambios
            recompensa = -PENALIZACION_LIMITE

        else:

            self.fila = nueva_fila
            self.columna = nueva_columna

            adc_nuevo = self.adc[
                self.fila, self.columna
            ]

            recompensa = (
                (adc_nuevo - adc_anterior) / ADC_MAX
                - COSTO_ACCION
            )

            terminado = bool(
                adc_nuevo >= self.umbral
            )

            if terminado:
                recompensa += RECOMPENSA_TERMINAL

        truncado = (
            self.pasos >= MAX_PASOS
            and not terminado
        )

        self.finalizado = terminado or truncado

        info = self.informacion()
        info["accion_invalida"] = accion_invalida

        return (
            self.estado(),
            float(recompensa),
            terminado,
            truncado,
            info
        )


# ============================================================
# 3. VERIFICACION DEL ENTORNO
# ============================================================

if __name__ == "__main__":

    for objetivo in ["P1", "P2", "P3"]:

        env = EntornoExperimental(objetivo)

        print("\n" + "=" * 50)
        print("OBJETIVO:", objetivo)
        print("=" * 50)

        print("Estados:", env.observation_space.n)
        print("Acciones:", env.action_space.n)
        print("Umbral ADC:", env.umbral)
        print("Estados terminales:", env.terminales)

        print("\nMatriz ADC:")
        print(env.adc)

        estado, info = env.reset(
            options={"estado": 0}
        )

        print("\nEstado inicial:", estado)
        print("Informacion:", info)

        resultado = env.step(0)

        print("\nResultado de una accion:")
        print(resultado)

        env.close()
