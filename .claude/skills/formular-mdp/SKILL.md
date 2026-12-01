---
name: formular-mdp
description: Formaliza estados, acciones, transiciones, recompensas, terminales y descuento del MDP en 04_modelado/MDP.md. Usar en G2 o cuando se apruebe una decisión que afecte al MDP.
---
**Procedimiento:** para cada componente: definición matemática, justificación (REF), alternativas consideradas, implicaciones computacionales (memoria de la tabla) y experimentales (qué mide el sensor). Auditar: propiedad de Markov, tratamiento de límites articulares, acción "quieto", condición inicial, terminales (éxito FK vs confirmación LDR, truncamiento por máximo de pasos ≠ terminal), shaping basado en potencial F=γΦ(s')−Φ(s) (no afirmar invariancia de la política óptima si no se cumple esa forma exacta).
**Restricción:** las alternativas se presentan con implicaciones; la elección la aprueba la propietaria (registro D-xx).
**Salida:** `04_modelado/MDP.md` + entrada en `decisiones_diseno.md`.
