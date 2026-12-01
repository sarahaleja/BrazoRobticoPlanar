---
paths:
  - "04_modelado/**"
  - "config/**"
---
# Modelado físico-matemático
- Cada cálculo sigue: (1) fenómeno/problema, (2) fundamento, (3) procedencia (REF-*/EXT-* o derivación propia), (4) hipótesis, (5) variables, (6) unidades, (7) desarrollo, (8) interpretación física, (9) aplicación, (10) limitaciones, (11) verificación numérica (script), (12) enlace con la etapa siguiente.
- Unidades: longitudes en mm, ángulos en grados en la interfaz y radianes en el cálculo; declararlo en cada ecuación.
- Distinguir q_cmd (ordenado) vs q_fis (alcanzado); p_FK (estimada) vs confirmación LDR (física).
- Prohibida la cinemática inversa en cualquier forma. El análisis por barrido de cinemática directa es válido solo como verificación.
- Ningún parámetro "provisional" se usa como definitivo; cambios en `config/robot_params.json` requieren entrada D-xx.
