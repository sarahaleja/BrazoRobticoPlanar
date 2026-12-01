---
name: analizar-hiperparametros
description: Evalúa sensibilidad a α, γ, ε (y su decaimiento) y max pasos en simulación. Usar tras tener el entorno validado (G3).
---
**Procedimiento:** barrido factorial reducido (p. ej. α∈{0.1,0.3,0.5}, γ∈{0.9,0.95,0.99}, ε0∈{0.3,1.0}) × ≥5 semillas × 4 objetivos; métricas: episodios hasta tasa de éxito ≥90 % en ventana de 20, pasos finales, recompensa acumulada. Presupuesto de cómputo declarado antes de correr.
**Salida:** tabla y figuras en `07_validacion/resultados/sim/barrido_<fecha>/`; recomendación justificada → `decisiones_diseno.md` como "requiere decisión".
**Restricción:** considerar el costo de episodios en hardware real (tiempo por paso medido en G1) al recomendar.
