---
name: auditar-modelo
description: Revisa ecuaciones, hipótesis, unidades y consistencia de un documento de modelado, del MDP o del código frente al modelo. Usar antes de aprobar una etapa G2/G3 o cuando cambie un parámetro.
---
**Entradas:** archivo a auditar; `config/robot_params.json`; índice académico.
**Procedimiento:**
1. Listar cada ecuación y comprobar: procedencia (REF/EXT o derivación), variables definidas, unidades homogéneas, dominio de validez.
2. Recalcular numéricamente al menos un caso por ecuación con script en `04_modelado/scripts/`.
3. Verificar coherencia Python ↔ C++ (mismas constantes, misma indexación `s = i1*N2 + i2`).
4. Verificar ausencia de cinemática inversa (`grep -riE "atan2.*acos|inverse|IK\b|cinematica inversa"` en código de control).
5. Clasificar hallazgos: Verificado / Provisional / Pendiente / Inconsistente / Requiere decisión.
**Salida:** `01_gestion/auditorias/AUD-<fecha>-<tema>.md` + resumen.
**Restricción:** no corrige; propone.
