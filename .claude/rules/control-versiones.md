---
paths:
  - ".github/**"
  - ".gitignore"
---
# Control de versiones
- Antes de commit: `git config user.name/user.email` (nivel local) = identidad autorizada por la propietaria; el hook lo verifica.
- Sin `Co-authored-by`, "Generated with", ni enlaces de sesión de IA en commits, PR, issues o releases.
- No `--force`, no `reset --hard`, no reescribir historia, no `git config --global`.
- Commits pequeños, mensaje técnico en español: `<area>: <cambio>` (p. ej. `modelado: cálculo 06 alcanzabilidad`).
- Cambios relevantes por rama + PR; releases solo para versiones verificadas.
