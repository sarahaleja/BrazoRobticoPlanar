---
name: analizar-resultados
description: Procesa registros (simulados o experimentales) y genera gráficas trazables: recompensa acumulada vs episodios (exigida por la rúbrica), pasos, tasa de éxito, ε, error final, trayectorias. Usar en G3/G5.
---
**Procedimiento:** script en `07_validacion/` que lee CSV crudo, nunca lo sobrescribe; produce datos procesados y figuras con: ejes con unidades, leyenda, condiciones (objetivo, semillas/corridas, α, γ, ε), etiqueta SIMULADO/EXPERIMENTAL y ruta del archivo de origen en el pie.
**Restricción:** media ± banda (desv. o IC) cuando haya varias corridas; incluir todas las corridas.
