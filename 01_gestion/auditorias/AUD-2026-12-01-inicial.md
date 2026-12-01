# AUD-2026-12-01 — Auditoría inicial (G0)

**Alcance:** entorno de trabajo, acceso a fuentes, enunciado, material académico, configuración de referencia. **Limitación principal:** los archivos de diseño del proyecto **no están accesibles** en este entorno (ver §2). La auditoría de CAD, STL, DXF, scripts, MDP preliminar y línea de trabajo queda **pendiente**.

## 1. Entorno
| Elemento | Resultado | Clasificación |
|---|---|---|
| Claude Code | 2.1.333; campos `attribution`, `.claude/rules` con `paths`, agentes (name, description, tools, model, skills) y hooks verificados contra el binario | Verificado |
| Git | 2.43.0 | Verificado |
| GitHub CLI | 2.89.0; `gh auth status`: **token GH_TOKEN inválido** | Inconsistente → bloqueo B-02 |
| Identidad Git global | `Claude <noreply@anthropic.com>`, prohibida por la regla de autoría | Inconsistente → bloqueo B-01 |
| Repositorios de la cuenta | 6 repos (ninguno relacionado con el proyecto); no existe `Robot-2GDL-QLearning` | Verificado |
| Python | 3.13 + numpy 2.5 + pytest 9.1; PlatformIO **no instalado** | Pendiente (instalar en G4) |

## 2. Archivos del proyecto
| Archivo | Ubicación buscada | Resultado | Clasificación |
|---|---|---|---|
| F3D, STL, DXF del brazo y tablero | Drive (búsqueda por extensión y nombre), carpetas Remote Control | No encontrados (los STL hallados son de otro proyecto) | Pendiente: la propietaria debe subirlos |
| Scripts de geometría | Drive | No encontrados | Pendiente |
| Posiciones objetivo | Drive | No encontrado; se usa la tabla de referencia | Provisional |
| Documento preliminar del MDP | Drive | No encontrado | Pendiente |
| Línea de trabajo preliminar | Drive | No encontrada | Pendiente |
| Selección de componentes | Drive | No encontrada | Pendiente |
| Enunciado «Idea 1 - Robot 2GDL» | Drive (docente) | Leído completo (4 pp) | Verificado |
| Material de la asignatura | Drive (docente) | 13 PDF indexados; **faltan U2_2 y U2_4** | Verificado / Pendiente |

Las carpetas de Remote Control del computador DESKTOP-Q1MPD87 («hidrocohete», «Motor KNSB 38mm») no se ofrecen a sesiones en la nube y, además, no corresponden a este proyecto.

## 3. Hallazgos técnicos
| # | Hallazgo | Evidencia | Clasificación |
|---|---|---|---|
| H-01 | 37 × 31 = 1147 estados con Δq = 5°, q1∈[0,180], q2∈[0,150]: coincide con el documento preliminar | script + `test_numero_de_estados…` | Verificado (teórico) |
| H-02 | Los 4 objetivos son alcanzables en el espacio continuo (d_min < 0,1 mm) con L1 = L2 = 100 mm | `alcanzabilidad_resultado.json` | Verificado (teórico, sujeto a D-05) |
| H-03 | En la malla de 5°, P1 y P3 quedan a 3,50 mm del estado más cercano; cada objetivo tiene **1** estado a ≤ 3,5 mm | idem | Requiere decisión (D-02) |
| H-04 | Un paso de 5° desplaza el efector 8,7–15,8 mm cerca de los objetivos | Jacobiano (FK) verificado por diferencias finitas | Verificado (teórico) |
| H-05 | Pose inicial (90°, 150°) → p = (−50,0; 13,4) mm, codo casi plegado | script | Provisional (D-05, D-06) |
| H-06 | El enunciado define la tabla sin el objetivo en el estado; el proyecto tiene 4 objetivos | REF-ENU-p2 | Requiere decisión (D-01) |
| H-07 | El enunciado pide Arduino IDE/ESP-IDF; la propuesta usa PlatformIO | REF-ENU-p3 | Propuesta (D-08) |
| H-08 | El informe IEEE está limitado a 6 páginas: la estructura extensa solicitada debe condensarse | REF-ENU-p4 | Verificado (restricción) |
| H-09 | La rúbrica asigna 35 pts a la implementación embebida y 20 a la demo: la ruta crítica es hardware/firmware, no documentación | REF-ENU-p3 | Verificado |
| H-10 | Diferencias entre el tablero de múltiples perforaciones y el de 4 objetivos, y posiciones iniciales distintas en los documentos | No auditable sin archivos | Pendiente |
| H-11 | TD(0), base de Q-Learning, no aparece en el material disponible (probablemente en U2_2) | índice | Pendiente |

## 4. Decisiones generadas
D-01 a D-09 (ver `decisiones_diseno.md`).
