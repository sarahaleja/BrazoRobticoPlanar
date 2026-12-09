# Entrenamiento físico y validación de P1

**Fecha:** 8 de diciembre de 2026.  
**Estado:** entrenamiento ejecutado y una validación greedy exitosa; reproducibilidad pendiente.

## 1. Objetivo y protocolo

Evaluar el aprendizaje tabular Q-learning ejecutado nativamente en ESP32 mediante interacción con el brazo físico de dos grados de libertad. Se ejecutaron consecutivamente `TRAIN 5`, `TRAIN 10`, `RUN` y `EXPORT`, sin reiniciar la tabla entre bloques. El registro serial reinicia la numeración de episodios en cada bloque; aquí se usa numeración acumulada.

## 2. Configuración experimental

| Parámetro | Valor |
|---|---|
| Objetivo P1 respecto al hombro | (-120, 120) mm |
| Longitudes nominales | 100 mm por eslabón |
| Inicio | (90°, 90°) |
| Malla servo 1 | 5–165°, incremento 5° |
| Malla servo 2 | 5–175°, incremento 5° |
| Estados | 33 × 35 = 1155 |
| Acciones | ±5° y ±15° por articulación, ocho en total |
| Tabla Q | 9240 valores float, 36960 bytes |
| Inicialización | cero |
| Alfa, gamma, epsilon | 0.1, 0.99, 0.2 |
| Máximo de pasos | 100 |
| ADC | 12 bits; promedio de 20 muestras |
| Estabilización | 1000 ms |
| Condición terminal | ADC ≥ 4000 y distancia ≤ 30 mm |

La cinemática directa usa θ1 = 180° − β1 y θ2 = 90° − β2, donde β son ángulos comandados. La posición nominal es x = L1 cos θ1 + L2 cos(θ1+θ2), y = L1 sin θ1 + L2 sin(θ1+θ2). No se utiliza cinemática inversa para seleccionar acciones.

Recompensa válida: r = (d_anterior − d_nueva)/400 + (ADC_nuevo − ADC_anterior)/4095 − 0.01 + 1 si terminal (sin el último sumando si no terminal). Acción fuera de límites: auto-transición con recompensa −1. Actualización Q: Q(s,a) ← Q(s,a) + α[r + γ max Q(s',a') − Q(s,a)], con término futuro cero en estado terminal. RUN selecciona acciones greedy, con desempate aleatorio, sin actualizar Q.

## 3. Resultados de entrenamiento

| Episodio acumulado | Bloque | Pasos | Retorno | Éxito | Inválidas | ADC final | Tiempo (s) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1 | 100 | -3.739036 | 0 | 3 | 2241.50 | 143.35 |
| 2 | 1 | 100 | -2.468862 | 0 | 2 | 2827.05 | 143.42 |
| 3 | 1 | 100 | -0.801554 | 0 | 0 | 1975.90 | 146.78 |
| 4 | 1 | 100 | -1.021291 | 0 | 0 | 2135.50 | 145.98 |
| 5 | 1 | 100 | -6.674900 | 0 | 6 | 2233.80 | 140.70 |
| 6 | 2 | 25 | 1.571990 | 1 | 0 | 4048.25 | 39.18 |
| 7 | 2 | 22 | 0.611062 | 1 | 1 | 4061.65 | 32.46 |
| 8 | 2 | 39 | 1.438363 | 1 | 0 | 4087.80 | 57.90 |
| 9 | 2 | 100 | -0.993526 | 0 | 0 | 2188.25 | 145.98 |
| 10 | 2 | 89 | -2.044622 | 1 | 3 | 4002.25 | 125.66 |
| 11 | 2 | 57 | 1.241172 | 1 | 0 | 4034.10 | 82.14 |
| 12 | 2 | 100 | -8.002158 | 0 | 7 | 2169.30 | 134.62 |
| 13 | 2 | 31 | 1.507789 | 1 | 0 | 4012.25 | 46.06 |
| 14 | 2 | 73 | 1.100817 | 1 | 0 | 4095.00 | 107.82 |
| 15 | 2 | 43 | 1.399658 | 1 | 0 | 4091.80 | 60.22 |

### Comparación por bloques

| Episodios | Éxitos | Tasa | Pasos totales | Pasos medios | Retorno medio | Inválidas | Tiempo acumulado (s) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 5 | 0 | 0.00% | 500 | 100.00 | -2.941129 | 11 | 720.23 |
| 10 | 8 | 80.00% | 579 | 57.90 | -0.216945 | 11 | 832.04 |
| 15 | 8 | 53.33% | 1079 | 71.93 | -1.125007 | 22 | 1552.27 |

El segundo bloque mejora de 0% a 80% de éxito, reduce los pasos medios de 100 a 57.9 (42.1%) y aumenta el retorno medio. Los 1079 pasos incluyen 22 acciones inválidas, por lo que se registran 1057 transiciones válidas. El retorno es la suma no descontada de recompensas del episodio; no equivale al valor Q. El tiempo acumulado excluye pausas entre comandos y el retorno a inicio previo al cronómetro de cada episodio.

En el primer bloque, episodio 5, paso 25, se alcanzó (75°,30°), distancia nominal 3.50 mm, pero ADC 3939.80: no se cumplió el criterio óptico. El último episodio de entrenamiento sí terminó en esa configuración con ADC 4091.80, 43 pasos y retorno 1.399658. La variación óptica es relevante incluso con igual comando angular.

## 4. Validación física de la política greedy

Registro final:
```text
PASO,P1,0,34,2,80,20,4095.00,5.88,1.146439,1,0
EPISODIO,P1,0,0,34,1.482167,1,0,4095.00,45900,0
```

| Indicador | Resultado |
|---|---:|
| Éxito | 1 |
| Pasos | 34 |
| Tiempo | 45.90 s |
| Retorno | 1.482167 |
| ADC final | 4095 |
| Distancia nominal final | 5.88 mm |
| Configuración final | (80°,20°) |
| Acciones inválidas | 0 |

### Trayectoria y oscilación

| Paso | β1 (°) | β2 (°) | ADC | Distancia (mm) |
|---:|---:|---:|---:|---:|
| 1 | 75 | 90 | 2145.65 | 100.06 |
| 5 | 55 | 70 | 2148.50 | 27.26 |
| 10 | 65 | 45 | 2570.65 | 16.94 |
| 13 | 80 | 25 | 2836.35 | 7.45 |
| 14 | 80 | 20 | 3867.00 | 5.88 |
| 15 | 80 | 15 | 2983.00 | 13.15 |
| 32 | 80 | 20 | 3910.00 | 5.88 |
| 33 | 80 | 15 | 3528.90 | 13.15 |
| 34 | 80 | 20 | 4095.00 | 5.88 |

Desde el paso 14 hasta el 34 se observan diez ciclos completos entre (80°,20°) y (80°,15°), mediante acciones 3 (−5° en servo 2) y 2 (+5°). El primer estado ya satisface la condición geométrica en el paso 14, pero no la óptica. En el paso 34 el ADC alcanza 4095 y termina el episodio. El éxito no demuestra una trayectoria óptima ni una política libre de ciclos. La variabilidad del ADC para un mismo estado angular sugiere que la representación discreta no captura toda la dinámica física y óptica; no se identifica experimentalmente su causa.

## 5. Limitaciones y conclusiones

- Se demuestra una ejecución exitosa del algoritmo embebido, no convergencia numérica de Q ni una tasa de éxito greedy generalizable.
- Solo se dispone de una validación greedy. Los 15 episodios de entrenamiento son dependientes entre sí y no constituyen pruebas independientes.
- Las distancias se calculan mediante cinemática directa nominal; no son mediciones metrológicas independientes del efector.
- ADC saturado no equivale a iluminancia calibrada. La variación puede involucrar iluminación, posicionamiento, holgura o ruido; no se aislaron causas.
- La tabla Q reside en RAM; cambiar objetivo o reiniciar elimina la tabla activa. EXPORT transmite texto, no crea un archivo ni permite por sí mismo restaurar la política.
- Se confirmó el guardado manual de la exportación por la operadora; su contenido no se ha inspeccionado ni verificado en este commit.

## 6. Trazabilidad y visualización pendiente

Fuentes: registros seriales de TRAIN 5 y TRAIN 10 (captura acumulada), y registro completo de RUN compartido durante la sesión experimental. La configuración se documenta según el firmware utilizado en la sesión, cuya copia local no se ha cotejado con una versión publicada en GitHub.

Ubicación propuesta de datos originales: `07_validacion/datos_crudos/entrenamiento_fisico/P1/`. Conservar los TXT de entrenamiento, RUN y EXPORT sin alterar. No se afirma que estén publicados en el repositorio.

Visualizaciones posteriores: retorno y pasos por episodio, éxito por bloque, ADC y distancia por paso, trayectoria reconstruida por cinemática directa, mapa de visitas, mapa de max Q y política greedy (incluyendo empates y estados no visitados). No se incluyen gráficas ni se modifica el firmware en este registro.

**Conclusión:** P1 presenta evidencia de aprendizaje físico y una validación exitosa, con una limitación de eficiencia asociada a la oscilación observada. P2 y P3 quedan fuera del alcance de este documento.
