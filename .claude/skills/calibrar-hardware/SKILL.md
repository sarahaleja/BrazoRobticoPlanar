---
name: calibrar-hardware
description: Diseña protocolos de caracterización de servos SG90, sistema LED-LDR e integración, con criterios de aceptación e incertidumbre. Usar en G1 antes de fijar tolerancias, umbrales o límites.
---
**Procedimiento:** cada protocolo en `07_validacion/protocolos/PROT-xx.md` con: objetivo, magnitud y unidad, montaje, instrumentos y su resolución, procedimiento paso a paso, número de repeticiones, formato del CSV crudo, análisis (media, desviación, incertidumbre tipo A/B), criterio de aceptación.
Servos: comando→ángulo (transportador/fotografía con escala), error, repetibilidad bidireccional (histéresis), holgura, tiempo de establecimiento, límites reales, efecto de carga, diferencia entre actuadores.
LDR: ambiente, LED directo, altura, desplazamiento lateral, orientación, tiempo de respuesta, ruido, repetibilidad; evaluar diferencial LED on/off; umbral por ROC (falsos +/−), no arbitrario.
**Restricción:** un protocolo no es un resultado; marcar "pendiente de ejecución" hasta tener CSV crudo.
