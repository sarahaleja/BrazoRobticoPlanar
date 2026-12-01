---
name: verificar-geometria
description: Analiza espacio de trabajo continuo y discretizado, alcanzabilidad de los objetivos, sensibilidad (jacobiano por cinemática directa) e incertidumbre angular. Usar al cambiar L1, L2, rangos, discretización u objetivos.
---
**Entradas:** `config/robot_params.json`.
**Procedimiento:** ejecutar `python3 04_modelado/scripts/verificar_alcanzabilidad.py` (solo FK sobre mallas). Reportar: distancia mínima objetivo-estado discreto, número de estados dentro de tolerancias candidatas, posición inicial cartesiana, celdas fuera del tablero.
**Restricciones:** la búsqueda exhaustiva por FK es análisis, no control; prohibido usar su resultado como política o para generar acciones.
**Salida:** tabla en `04_modelado/espacio_trabajo.md` con fecha y commit del script.
**Verificación:** el script corre en CI (`tests.yml`).
