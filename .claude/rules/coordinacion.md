# Coordinación de agentes y consumo de contexto
- Delegar solo tareas grandes y acotadas; tareas pequeñas en la sesión principal.
- Cada delegación especifica: objetivo, entradas, secciones relevantes, archivos autorizados, restricciones, resultado esperado, criterio de aceptación.
- Un archivo = un agente a la vez; una fuente = un auditor a la vez.
- Respuesta de agente: resumen, archivos modificados, pruebas, hallazgos, limitaciones, decisiones pendientes (≤ 20 líneas); detalle en archivos.
- No volcar logs completos de compilación/simulación al contexto (usar `tail`).
