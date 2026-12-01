# Resumen de la simulación (G3): resultados SIMULADOS

**Experimento:** `sim_base_2026-12-01` (commit 9e915e5). Entorno de `04_modelado/MDP.md` con los valores iniciales. Agente Q-Learning tabular (`05_simulacion/q_learning.py`): α = 0,3, γ = 0,95, ε = 0,98ᵏ con mínimo 0,05. **10 semillas × 4 objetivos × 400 episodios.**
**Reproducir:**
```bash
python3 05_simulacion/experimentos.py --config 05_simulacion/config/base.json
```
```bash
python3 07_validacion/analizar_sim.py 07_validacion/resultados/sim/sim_base_2026-12-01
```
**Figuras:** `07_validacion/graficas/sim_base_2026-12-01_recompensa.png` (recompensa acumulada vs episodios, exigida por la rúbrica) y `..._pasos.png`.

## Resultados (mediana de 10 semillas)

| Objetivo | Episodio en que la política aprendida llega siempre (mediana / máx.) | Movimientos hasta ese punto | Tiempo estimado en el robot (a 0,3 s/mov.) | Camino aprendido / mínimo | Éxito en los últimos 50 episodios |
|---|---|---:|---:|---|---:|
| P1 | 39,5 / 63 | 3 832 | ≈19 min | 21 / 21 | 100 % |
| P2 | 33 / 60 | 3 995 | ≈20 min | 29 / 25 | 100 % |
| P3 | 29 / 50 | 3 871 | ≈19 min | 36 / 33 | 100 % |
| P4 | 20 / 50 | 2 393 | ≈12 min | 18 / 18 | 100 % |

**Para el robot:** con 100 episodios por objetivo se cubre con margen el peor caso (63 episodios). El costo es de 4 700 a 7 900 movimientos, ≈ 23–39 min por objetivo y ≈ 2 h para los cuatro, si el movimiento dura 0,3 s (por medir en G1).

## Hallazgos
1. **El agente aprende a llegar a los 4 objetivos** en 20–40 episodios (mediana) y no vuelve a fallar.
2. **P1 y P4 convergen al camino mínimo; P2 y P3 quedan 3–4 movimientos por encima.** No se resuelve con más entrenamiento: con 3000 episodios, P2 sigue en 29 movimientos. El óptimo exacto del modelo es 25/33, verificado por iteración de valor solo como análisis.
   **Causa identificada:** el término de acercamiento empuja hacia la reducción inmediata de la distancia euclidiana. En q = (65°, 130°), rumbo a P2, el agente sigue bajando el hombro, se pasa del objetivo y luego vuelve. La acción correcta casi no se explora: su valor aprendido es 8,8 frente a 47,9 óptimo.
3. **Compromiso velocidad–optimalidad** (barrido de 18 configuraciones, 5 semillas, `resultados/sim/barrido_2026-12-01/barrido.csv`):

| Acercamiento | Episodios hasta llegar | Movimientos hasta llegar | Exceso medio sobre el óptimo |
|---|---:|---:|---:|
| Fuerte (escala 10 mm), actual | ~25–40 | ~3 200–5 700 | 0,7–1,7 mov. |
| Débil (escala 40 mm) | ~190–245 | ~19 000–25 000 | 0,0–0,5 mov. |
| Sin acercamiento | ~250–310 | ~31 000–35 000 | 0,0–0,5 mov. |

Con acercamiento fuerte se aprende unas 6 veces más rápido, a cambio de caminos 1–4 movimientos más largos en algunos objetivos. Con el tiempo de robot disponible, es la configuración recomendada.

## Limitaciones
- La simulación supone servos exactos (q_fís = q_cmd) y éxito por distancia ≤ 5 mm. El robot real tendrá error angular y detección por la LDR (`MDP.md` §8).
- Ni la inicialización optimista (Q₀ = 60 o 120) ni la exploración más lenta mejoraron la optimalidad dentro de 400 episodios.
- Corrección registrada: una primera versión de `experimentos.py` guardaba en `pasos` los movimientos de la evaluación greedy, no los del episodio de entrenamiento. Se corrigió y se agregó una prueba de regresión. Los resultados de esta página son los de la versión corregida.
