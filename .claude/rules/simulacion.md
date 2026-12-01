---
paths:
  - "05_simulacion/**"
---
# Simulación numérica
- Q-Learning tabular explícito en NumPy; sin librerías RL que oculten el algoritmo; sin IK.
- Semilla explícita por experimento (`numpy.random.default_rng(seed)`); guardar commit, semilla y parámetros en `meta.json`.
- Indexación de estado idéntica al firmware: `s = i1 * N2 + i2`; acciones con el mismo orden que `config.h`.
- Truncamiento por máximo de pasos ≠ estado terminal: no anular el bootstrap en truncamiento.
- Resultados en `07_validacion/resultados/sim/` etiquetados SIMULADO.
