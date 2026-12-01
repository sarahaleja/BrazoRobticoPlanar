# Brazo Robótico Planar de 2 DOF (Robot-2GDL-QLearning) — instrucciones de sesión

Proyecto de Diseño de Agentes Inteligentes 2026-2 (Ingeniería Física, Unicauca). Agente Q-Learning tabular en ESP32 que controla un brazo planar 2GDL (SG90) para alcanzar 4 objetivos con confirmación óptica (LDR en la punta del eslabón 2, LED en el botón objetivo; D-12). Entrega y sustentación: **2026-12-09**.

## Arranque de contexto (leer solo esto al iniciar)
1. `01_gestion/estado_proyecto.md` — etapa actual, bloqueos, próximas acciones.
2. `01_gestion/decisiones_diseno.md` — decisiones aprobadas y pendientes (D-xx).
3. Consultar otros archivos solo si la tarea lo exige. Material académico: usar `00_referencias/indice_referencias.md` y leer únicamente las páginas citadas.

## Reglas transversales (no negociables)
- Algoritmo de aprendizaje: **solo Q-Learning tabular**. Prohibido cinemática inversa (en código, simulación, generación de políticas o análisis de acciones). Cinemática directa permitida.
- No introducir Dyna-Q, SARSA, aproximación de funciones, redes, planificación ni controladores alternativos sin autorización.
- Parámetros: fuente única `config/robot_params.json`; cada valor tiene estado (verificado/provisional/pendiente/requiere_decision). No promover a "verificado" sin evidencia.
- Separar estrictamente resultados **teóricos / simulados / experimentales**. Nunca inventar datos, páginas ni ecuaciones.
- No modificar diseños CAD/STL/DXF originales ni el material académico (hook de protección activo).
- Decisiones físicas o matemáticas que cambien el modelo requieren aprobación de la propietaria → registrar en `decisiones_diseno.md` como "requiere decisión".
- **Autoría**: Claude es herramienta, no autor. Sin `Co-authored-by`, sin firmas "Generated with", sin identidades de Claude/Anthropic en git. Verificar `git config user.name/user.email` (local al repo) antes de cada commit; el hook `verificar_commit.sh` bloquea violaciones.
- No publicar material del profesor (ignorado por git) ni credenciales.

## Coordinación
- Sesión principal = ingeniería de sistemas e integración. Delegar a `.claude/agents/` solo tareas grandes y bien acotadas (ver `.claude/rules/coordinacion.md`).
- Resultados extensos → archivos; al contexto, solo resúmenes con rutas.
- Al cerrar una actividad: actualizar `estado_proyecto.md` (skill `actualizar-proyecto`).
