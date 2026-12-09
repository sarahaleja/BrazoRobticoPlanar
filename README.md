# Brazo Robótico Planar de 2 DOF — Agente Q-Learning

Repositorio: `sarahaleja/BrazoRobticoPlanar` (público).

Agente de aprendizaje por refuerzo (**Q-Learning tabular**) ejecutado en un **ESP32** que aprende a llevar el efector de un brazo planar de dos grados de libertad (2 × SG90, L1 = L2 = 100 mm) desde una pose inicial fija hasta uno de cuatro objetivos sobre un tablero de 320 × 270 mm. La llegada se confirma ópticamente: una LDR GL5528 en la punta del eslabón 2 detecta la luz de un LED alojado en un botón reposicionable.

Proyecto de la asignatura *Diseño de Agentes Inteligentes 2026-2*, Ingeniería Física, Universidad del Cauca. Entrega: 9 de diciembre de 2026.

> Restricciones del enunciado: solo métodos vistos en la asignatura; **prohibida la cinemática inversa**; la cinemática directa se usa únicamente para estimar la posición del efector.

## Estado
Ver [`01_gestion/estado_proyecto.md`](01_gestion/estado_proyecto.md). Etapa actual: **G0, consolidación de requisitos**. Aún no hay resultados simulados ni experimentales.

## Estructura
| Carpeta | Contenido |
|---|---|
| `00_referencias/` | Índice de referencias. El material del docente **no se versiona** |
| `01_gestion/` | Requisitos, trazabilidad, decisiones, riesgos, línea de trabajo, auditorías |
| `02_mecanica/` | CAD (F3D), STL, DXF del tablero, scripts de geometría, caracterización |
| `03_electronica/` | Componentes, conexiones, calibración |
| `04_modelado/` | Geometría, cinemática directa, espacio de trabajo, MDP, Q-Learning |
| `05_simulacion/` | Entorno y agente en Python (NumPy), pruebas |
| `06_firmware/` | Firmware ESP32 (framework Arduino, PlatformIO) |
| `07_validacion/` | Protocolos, datos crudos, procesados, resultados, gráficas |
| `08_informe/` | Informe IEEE (≤ 6 páginas) |
| `docs/` | Memoria técnica (GitHub Pages) |
| `config/robot_params.json` | **Fuente única de parámetros** con su estado de verificación |

## Reproducir las verificaciones
```bash
python3 -m pip install numpy pytest
python3 -m pytest -q 05_simulacion/tests
python3 04_modelado/scripts/verificar_alcanzabilidad.py
```

## Autoría
La autoría corresponde exclusivamente a las integrantes del equipo: Sarah Alejandra Cabeza Longo (propietaria del repositorio) y Laura Daniela Torres Artunduaga.
