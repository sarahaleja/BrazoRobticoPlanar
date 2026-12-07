# Cinemática directa del montaje experimental

Origen en el hombro; Y positivo hacia la extensión de referencia, X positivo a la derecha mirando desde la base. Consignas beta1, beta2 distintas de los ángulos matemáticos theta1, theta2.

theta1 = 180° − beta1; theta2 = 90° − beta2 (relativo al primer eslabón).

x = L1 cos(theta1) + L2 cos(theta1 + theta2)
y = L1 sin(theta1) + L2 sin(theta1 + theta2)

Convertir grados a radianes al evaluar en Python. L1 = L2 = 100 mm nominales.

| Consigna | theta1 | theta2 | x nominal mm | y nominal mm | Observación |
|---|---:|---:|---:|---:|---|
| 90 90 | 90 | 0 | 0 | 200 | alineación aproximada |
| 45 90 | 135 | 0 | -141.42 | 141.42 | giro antihorario hombro |
| 135 90 | 45 | 0 | 141.42 | 141.42 | giro horario hombro |
| 90 45 | 90 | 45 | -70.71 | 170.71 | giro antihorario codo |
| 90 135 | 90 | -45 | 70.71 | 170.71 | giro horario codo |

Cinco fotografías revisadas visualmente; originales conservados fuera del repositorio por decisión de la propietaria. No se midieron ángulos ni posiciones con metrología calibrada. No confundir coordenadas nominales con mediciones físicas.

## Comparación con objetivos

| Objetivo | Consigna experimental | FK nominal (mm) | Objetivo de diseño (mm) |
|---|---|---|---|
| P1 | 76.95, 26.1 | -120.00, 120.00 | -120, 120 |
| P2 | 113, 45 | 1.61, 184.77 | 0, 180 |
| P3 | 108, 163 | 130.89, 93.36 | 120, 120 |

Las diferencias son discrepancias respecto al diseño, no errores medidos. No ajustar parámetros mediante cinemática inversa. La sección montaje_experimental de config/robot_params.json es la referencia vigente; las claves históricas permanecen para compatibilidad. El generador config.h y simulador no se han migrado; cualquier comprobación de hash del JSON puede requerir regeneración posterior. No se modifica el MDP ni se entrena el agente.
