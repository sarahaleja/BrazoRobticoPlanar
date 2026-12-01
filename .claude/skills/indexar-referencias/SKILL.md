---
name: indexar-referencias
description: Indexa el material académico por documento, página, concepto y ecuación en 00_referencias/indice_referencias.md. Usar al incorporar un PDF nuevo de la asignatura o al citar una fuente.
---
**Objetivo:** que cualquier cita apunte a documento + página verificable, sin releer PDFs completos.
**Entradas:** PDF en `00_referencias/material_asignatura/` (no versionado).
**Procedimiento:**
1. `pdfinfo` para número de páginas; `pdftotext -layout -f p -l p` por página.
2. Registrar título de cada página y los conceptos (agente, entorno, estado, acción, recompensa, política, MDP, retorno, Bellman, TD, Q-Learning, ε-greedy).
3. Copiar la ecuación **tal como aparece**; si la extracción es ilegible, marcar "verificar visualmente" (leer la página con Read sobre el PDF).
4. Añadir fila: ID `REF-Ux_y-pN`, documento, unidad, página, concepto, ecuación, aplicación en el proyecto, ruta.
**Restricciones:** no inventar páginas/ecuaciones; bibliografía externa en tabla separada (`EXT-*`).
**Verificación:** cada ID nuevo abre la página correcta (muestreo de 3 filas).
