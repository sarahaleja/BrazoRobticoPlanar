
from collections import defaultdict

import numpy as np


# ============================================================
# 1. POLITICA EPSILON-GREEDY
# ============================================================

def epsilon_greedy(Q, state, epsilon, num_actions, rng):

    # Exploracion
    if rng.random() < epsilon:
        return int(rng.integers(num_actions))

    # Explotacion
    valores = np.array([
        Q[(state, a)]
        for a in range(num_actions)
    ])

    mejores_acciones = np.flatnonzero(
        valores == valores.max()
    )

    return int(rng.choice(mejores_acciones))


# ============================================================
# 2. Q-LEARNING TABULAR
# ============================================================

def tabular_q_learning_control(
    env,
    num_episodes=1000,
    alpha=0.1,
    gamma=0.99,
    epsilon=0.1,
    seed=42
):

    Q = defaultdict(float)

    num_actions = env.action_space.n
    rng = np.random.default_rng(seed)

    historial = []

    for episode in range(num_episodes):

        state, _ = env.reset(
            seed=seed if episode == 0 else None
        )

        done = False

        recompensa_total = 0.0
        pasos = 0
        acciones_invalidas = 0

        while not done:

            # Seleccion de la accion
            action = epsilon_greedy(
                Q,
                state,
                epsilon,
                num_actions,
                rng
            )

            # Interaccion con el entorno
            next_state, reward, terminated, truncated, info = (
                env.step(action)
            )

            done = terminated or truncated

            # Valor maximo del estado siguiente
            q_next = (
                0.0 if terminated else
                max(
                    Q[(next_state, a)]
                    for a in range(num_actions)
                )
            )

            # Objetivo TD
            td_target = reward + gamma * q_next

            # Error TD
            td_error = td_target - Q[(state, action)]

            # Actualizacion de la tabla Q
            Q[(state, action)] += alpha * td_error

            # Actualizacion del estado
            state = next_state

            # Registro de resultados
            recompensa_total += reward
            pasos += 1

            acciones_invalidas += int(
                info["accion_invalida"]
            )

        historial.append({
            "episodio": episode + 1,
            "recompensa_total": recompensa_total,
            "pasos": pasos,
            "exito": int(terminated),
            "truncado": int(truncated),
            "acciones_invalidas": acciones_invalidas,
            "adc_final": info["adc"],
            "estado_final": state
        })

    return Q, historial


# ============================================================
# 3. CONVERSION DE LA TABLA Q
# ============================================================

def convertir_tabla_q(Q, num_states=25, num_actions=4):

    return np.array([
        [
            Q[(s, a)]
            for a in range(num_actions)
        ]
        for s in range(num_states)
    ])


# ============================================================
# 4. PRUEBA INICIAL DEL ALGORITMO
# ============================================================

if __name__ == "__main__":

    from entorno_experimental import EntornoExperimental

    for objetivo in ["P1", "P2", "P3"]:

        env = EntornoExperimental(objetivo)

        Q, historial = tabular_q_learning_control(env)

        tabla = convertir_tabla_q(Q)

        exitos = np.array([
            h["exito"] for h in historial
        ])

        pasos = np.array([
            h["pasos"] for h in historial
        ])

        print("\n" + "=" * 50)
        print("OBJETIVO:", objetivo)
        print("=" * 50)

        print("Dimension tabla Q:", tabla.shape)
        print("Episodios:", len(historial))

        print(
            "Tasa de exito total:",
            round(exitos.mean() * 100, 2),
            "%"
        )

        print(
            "Exito ultimos 100 episodios:",
            round(exitos[-100:].mean() * 100, 2),
            "%"
        )

        print(
            "Pasos promedio primeros 100 episodios:",
            round(pasos[:100].mean(), 2)
        )

        print(
            "Pasos promedio ultimos 100 episodios:",
            round(pasos[-100:].mean(), 2)
        )

        print("\nTabla Q final:")
        print(np.round(tabla, 4))

        env.close()
