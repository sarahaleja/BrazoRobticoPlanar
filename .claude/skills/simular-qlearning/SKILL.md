---
name: simular-qlearning
description: Ejecuta experimentos reproducibles del agente Q-Learning en la simulación Python (05_simulacion). Usar en G3 para entrenar/evaluar por objetivo y generar curvas.
---
**Entradas:** `05_simulacion/config/<exp>.json` (semilla, α, γ, ε y su decaimiento, episodios, objetivo).
**Procedimiento:** `python3 05_simulacion/experiments.py --config <exp>.json` → guarda CSV por episodio (ep, objetivo, pasos, recompensa acumulada, éxito, ε, α, γ, distancia final) y `meta.json` (commit, semilla, fecha) en `07_validacion/resultados/sim/<exp_id>/`.
**Restricciones:** varias semillas (≥5) antes de concluir; reportar media ± desviación; nunca descartar corridas.
**Verificación:** re-ejecutar con la misma semilla reproduce el CSV bit a bit.
