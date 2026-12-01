# Línea de trabajo: Stage-Gate y cronograma

Fecha de corte: **2026-12-01 (martes)**. Entrega y sustentación: **2026-12-09 (miércoles)**. Quedan 7 días hábiles de trabajo y 1 de sustentación.
La línea de trabajo preliminar de la propietaria aún no está en el repositorio. Este documento la reemplazará o se fusionará con ella cuando se incorpore, sin borrar la original.

## Ruta crítica
D-05/D-02 (convención y tolerancia) → G2 MDP aprobado → G4 firmware Q-Learning → **G5 entrenamiento físico** → curvas → G6 informe.
G1 (caracterización) alimenta D-02 y D-05 y debe ir en paralelo con G2. G3 (simulación) va en paralelo con G4 una vez aprobado el MDP.

**Estimación teórica, por medir en G1:** si un paso de 5° tarda ~0,2 s (movimiento + establecimiento + lectura ADC), un episodio de 50 pasos dura ~10 s y 300 episodios por objetivo ~50 min, unas 3–4 h para los 4 objetivos. Hay que confirmarlo antes de fijar el número de episodios (D-07).

## Cronograma

| Día | Fecha | Etapas | Entregable del día |
|---|---|---|---|
| 1 | Mar 1 dic | **G0** | Repositorio, auditoría, requisitos, decisiones abiertas (hoy) |
| 2 | Mié 2 dic | **G1** ∥ **G2** | PROT-01..03 ejecutados (servos, LDR); decisiones D-01..D-05 tomadas; MDP aprobado |
| 3 | Jue 3 dic | **G3** ∥ **G4** | Simulación con pruebas; firmware base (PWM, ADC, serial, cinemática directa) en placa |
| 4 | Vie 4 dic | **G4** | Q-Learning embebido; paridad Python↔C++; prueba funcional de un episodio real |
| 5–6 | Sáb 5 – Dom 6 | **G5** | Entrenamiento físico de P1–P4, registros crudos, repetibilidad |
| 7 | Lun 7 dic | G5 → **G6** | Curvas, comparación simulación↔experimento, borrador IEEE |
| 8 | Mar 8 dic | **G6** | Informe final (≤ 6 pp), Pages, ensayo de la demo (cronometrado, 15 min) |
| 9 | Mié 9 dic | — | Sustentación |

Holgura: medio día 7 y la tarde del día 8. Si G5 se retrasa, se priorizan **2 objetivos** completos (mínimo del enunciado) sobre 4 incompletos.

## Etapas

| Gate | Entradas | Responsable (agente) | Criterio de aceptación | Evidencia |
|---|---|---|---|---|
| **G0** Referencias y requisitos | Enunciado, material, archivos existentes | Sesión principal + academic-auditor | Requisitos con ID y fuente; decisiones abiertas listadas; índice académico | `requerimientos.md`, `indice_referencias.md`, `AUD-2026-12-01-inicial.md` |
| **G1** Caracterización física | Hardware montado | validation-engineer (protocolos); propietaria (mediciones) | L1, L2 medidos; curva comando→ángulo por servo; límites reales; umbral LDR por ROC con FP/FN | CSV en `07_validacion/datos_crudos/`, `caracterizacion.md` |
| **G2** Modelo | G0, datos de G1 | mathematical-modeler + academic-auditor | Cálculos 01–22 con plantilla; D-01..D-05 aprobadas; auditoría sin hallazgos «Inconsistente» | `04_modelado/*.md`, AUD-G2 |
| **G3** Simulación | MDP aprobado | rl-simulation-engineer | Pruebas pasan; ≥5 semillas × 4 objetivos; tasa de éxito y curvas | `07_validacion/resultados/sim/` |
| **G4** Embebido | MDP aprobado, G1 | embedded-systems-engineer | Compila (PIO y Arduino IDE); paridad con Python; RAM con margen ≥ 30 %; episodio real ejecutado | log resumido, prueba de paridad |
| **G5** Validación experimental | G4 | propietaria (operación) + validation-engineer | Curvas experimentales de los 4 objetivos (≥ 2 mínimo); éxito confirmado por la LDR; repetibilidad | `datos_crudos/`, figuras EXPERIMENTAL |
| **G6** Informe y sustentación | G3–G5 | scientific-editor | IEEE ≤ 6 pp; matriz de trazabilidad completa; ensayo de demo | PDF, Pages, checklist |

Un gate se aprueba con evidencia. Que las pruebas automáticas pasen **no** basta para G1, G4 y G5.
