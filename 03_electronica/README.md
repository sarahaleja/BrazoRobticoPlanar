# Memoria técnica de la electrónica y del firmware

**Brazo Robótico Planar de 2 DOF con agente Q-Learning tabular en ESP32**
Diseño de Agentes Inteligentes 2026-2 · Ingeniería Física · Universidad del Cauca

Este documento describe el hardware electrónico del brazo, el dimensionamiento de cada circuito, la arquitectura del firmware que se ejecuta en el ESP32 y la forma en que ambos se integran con el agente de Q-Learning. Su propósito es doble: servir de guía de montaje y de memoria de cálculo verificable.

### Convención sobre el origen de cada valor

Cada número del documento indica su origen, porque mezclar valores de distinta naturaleza es la fuente de error más frecuente en un informe experimental.

| Etiqueta | Significado |
| :--- | :--- |
| **Nominal** | Valor de diseño o de catálogo (resistencia comercial, tensión de la fuente). |
| **Teórico** | Resultado de un modelo con supuestos explícitos (por ejemplo, la resistencia óptima del divisor). |
| **Calculado** | Resultado numérico de [`calculos_electronica.py`](calculos_electronica.py) a partir de valores nominales y supuestos. |
| **Experimental** | Valor medido en el montaje real. **En esta versión no hay ningún valor experimental de la electrónica**: todos los procedimientos de la sección 10 están pendientes. |

Los parámetros del hardware se leen de la fuente única [`config/robot_params.json`](../config/robot_params.json), donde cada valor tiene un estado (`aprobado`, `provisional`, `pendiente`). El firmware los recibe a través de [`config.h`](../06_firmware/BrazoQLearning/config.h), que se genera automáticamente.

---

## Índice

1. [Arquitectura general](#1-arquitectura-general)
2. [Componentes](#2-componentes)
3. [Alimentación y desacoplo](#3-alimentación-y-desacoplo)
4. [Servomotores](#4-servomotores)
5. [Detección óptica](#5-detección-óptica)
6. [Esquema eléctrico completo](#6-esquema-eléctrico-completo)
7. [Arquitectura del firmware](#7-arquitectura-del-firmware)
8. [Integración hardware-software](#8-integración-hardware-software)
9. [Compilación y operación](#9-compilación-y-operación)
10. [Calibración y validación](#10-calibración-y-validación)
11. [Referencias](#11-referencias)
12. [Anexo A. Inconsistencias y decisiones pendientes](#anexo-a-inconsistencias-y-decisiones-pendientes)
13. [Anexo B. Reproducibilidad de figuras y cálculos](#anexo-b-reproducibilidad-de-figuras-y-cálculos)

**Figuras:** [1](#fig1) · [2](#fig2) · [3](#fig3) · [4](#fig4) · [5](#fig5) · [6](#fig6) · [7](#fig7)

---

## 1. Arquitectura general

El sistema tiene tres dominios eléctricos separados que comparten una única referencia de tierra:

* **Lógica (3,3 V).** El ESP32 DevKit V1 se alimenta por USB desde el PC. Su regulador entrega 3,3 V al microcontrolador, al divisor de la LDR y, a través de un GPIO, al LED del botón.
* **Potencia (5 V).** Una fuente externa de 5 V y 2 A alimenta exclusivamente los dos servos SG90. Así, los picos de corriente de los motores no pasan por el regulador del ESP32 ni por el puerto USB.
* **Comunicación.** El enlace serie USB a 115 200 baudios transporta los comandos del operador y los registros CSV del aprendizaje hacia [`07_validacion/registrar_serial.py`](../07_validacion/registrar_serial.py).

El lazo de percepción es óptico: la **LDR** viaja en el extremo del eslabón 2 y el **LED rojo** está en el botón objetivo, que se reposiciona a mano entre P1 y P4 (decisión D-12 en [`decisiones_diseno.md`](../01_gestion/decisiones_diseno.md)). Cuando la punta queda sobre el botón, la luz del LED llega a la LDR y el agente recibe la confirmación de llegada.

<a id="fig1"></a>
![Figura 1. Arquitectura funcional](figuras/fig1_arquitectura.svg)

***Figura 1.*** *Arquitectura funcional. Los colores indican el tipo de señal: rojo, alimentación; azul, PWM; verde, analógica; naranja, digital; gris, datos o acoplamiento físico.*

---

## 2. Componentes

***Tabla 1.*** *Lista de componentes. La columna «Estado» corresponde al parámetro en `robot_params.json`.*

| Ref. | Componente | Valor / modelo | Función | Origen del valor | Estado |
| :--- | :--- | :--- | :--- | :--- | :--- |
| U1 | Placa de desarrollo | ESP32 DevKit V1 (ESP32-WROOM-32, 30 pines) | Agente Q-Learning, PWM, ADC, puerto serie | Nominal | aprobado |
| J1, J2 | Servomotor | TowerPro SG90 (×2) | Articulaciones del hombro (q1) y del codo (q2) | Nominal (enunciado) | aprobado |
| V1 | Fuente externa | 5 V, 2 A | Alimentación de los servos | Nominal | aprobado |
| C1 | Capacitor electrolítico | 1000 µF, ≥ 10 V | Reserva de carga para los picos de los servos | Nominal | provisional |
| C2 | Capacitor cerámico | 100 nF | Desacoplo de alta frecuencia | Nominal | provisional |
| LDR1 | Fotorresistencia | GL5528 | Sensor de llegada (extremo del eslabón 2) | Nominal | aprobado (D-12) |
| R1 | Resistencia del divisor | 4,7 kΩ, 1/4 W | Convierte la resistencia de la LDR en tensión | Nominal; el óptimo está pendiente de medición (§5.3) | provisional |
| D1 | LED | Rojo, 5 mm | Emisor en el botón objetivo | Nominal | aprobado |
| R2 | Resistencia del LED | 150 Ω, 1/4 W | Limita la corriente del LED | Calculado (§5.6) | aprobado |
| — | Cableado | Hilo flexible, protoboard o placa perforada | Interconexión con tierra común | — | — |

El firmware no usa los valores de R1, R2, C1 ni C2: se registran en `robot_params.json` para que la documentación, las figuras y los cálculos lean la misma fuente.

---

## 3. Alimentación y desacoplo

### 3.1 Arquitectura

<a id="fig2"></a>
![Figura 2. Alimentación y desacoplo](figuras/fig2_alimentacion.svg)

***Figura 2.*** *Alimentación de los servos. C1 y C2 van en paralelo, lo más cerca posible de los conectores J1 y J2. La tierra de la fuente se une a la tierra del ESP32 (tierra común); el positivo de 5 V no se conecta al ESP32.*

La tierra común es obligatoria. La señal PWM se genera respecto a la tierra del ESP32 y el servo la interpreta respecto a la suya; si ambas no están unidas, la señal carece de referencia y el servo se comporta de forma errática.

### 3.2 Presupuesto de corriente

La corriente de la rama de potencia es la suma de las corrientes de los servos y debe ser menor que la capacidad de la fuente:

```math
I_{5\,\mathrm{V}} = I_{J1} + I_{J2} \le I_{\mathrm{fuente}} = 2\ \mathrm{A}
\tag{1}
```

El fabricante del SG90 no especifica la corriente en movimiento ni la de bloqueo, de modo que la ecuación (1) solo puede evaluarse con supuestos. La tabla 2 muestra el margen para tres corrientes supuestas por servo; el valor real se obtiene con el procedimiento P-6 (§10).

***Tabla 2.*** *Presupuesto de corriente (calculado con corrientes supuestas, no medidas).*

| Rama | Consumo | Tipo de valor |
| :--- | :--- | :--- |
| 3,3 V: LED D1 | 8,67 mA | Calculado, ec. (13) |
| 3,3 V: divisor LDR1–R1 (máximo, con R_LDR = 2 kΩ) | 0,49 mA | Calculado, ec. (6) |
| 3,3 V: total de los periféricos | 9,16 mA | Calculado |
| 5 V: dos servos a 0,25 A cada uno | 0,50 A (25 % de la fuente) | Calculado con supuesto |
| 5 V: dos servos a 0,50 A cada uno | 1,00 A (50 %) | Calculado con supuesto |
| 5 V: dos servos a 0,75 A cada uno | 1,50 A (75 %) | Calculado con supuesto |

La corriente del ESP32 no figura en la tabla porque la suministra el puerto USB, no la fuente de 5 V.

### 3.3 Dimensionamiento del capacitor de desacoplo

Cuando un servo arranca, su corriente crece más rápido de lo que pueden responder la fuente y los cables. Durante ese intervalo Δt, C1 entrega la carga y su tensión cae según la definición de capacidad, $Q = CV$:

```math
\Delta V = \frac{I\,\Delta t}{C}
\tag{2}
```

***Tabla 3.*** *Caída de tensión en C1 = 1000 µF para pulsos de corriente supuestos (calculado). Es una cota superior, porque supone que la fuente no aporta corriente durante Δt.*

| I [A] | Δt [ms] | ΔV [V] |
| :---: | :---: | :---: |
| 0,5 | 0,5 | 0,25 |
| 0,5 | 1,0 | 0,50 |
| 1,0 | 1,0 | 1,00 |

Con 1000 µF, la caída se mantiene en décimas de voltio para pulsos de 0,5 A de hasta 1 ms. C2 (100 nF) no aporta una reserva de carga apreciable: su función es ofrecer un camino de baja impedancia al ruido de conmutación de alta frecuencia, frente al cual el electrolítico presenta una inductancia parásita mayor. La tensión nominal de C1 debe superar los 5 V con margen (≥ 10 V) y su polaridad debe respetarse.

---

## 4. Servomotores

### 4.1 Señal de control

El SG90 interpreta el **ancho del pulso** de una señal periódica de 50 Hz (periodo T = 20 ms). El firmware usa la librería ESP32Servo, que genera la señal con el periférico LEDC del ESP32. El ciclo útil es:

```math
D = \frac{t_p}{T}, \qquad T = 20\,000\ \mu\mathrm{s}
\tag{3}
```

Con los pulsos calibrados por la propietaria (570 µs a 2500 µs, D-14), D varía entre 2,85 % y 12,50 % (calculado).

### 4.2 Del ángulo del modelo al ancho de pulso

El firmware convierte el ángulo articular del modelo en ángulo de servo θ, aplicando un offset y, en el codo, una posible inversión del sentido de giro. Después lo convierte en microsegundos por **interpolación lineal por tramos** entre los tres pulsos medidos por la propietaria para 0°, 90° y 180° de cada servo ($P_0$, $P_{90}$, $P_{180}$; sketch de calibración [`SERVOS1Y2JUNTAS.ino`](../07_validacion/datos_crudos/calibracion_servos/SERVOS1Y2JUNTAS.ino), D-14):

```math
t_p(\theta) =
\begin{cases}
P_0 + (P_{90}-P_0)\,\dfrac{\theta}{90^\circ}, & 0^\circ \le \theta \le 90^\circ \\[2mm]
P_{90} + (P_{180}-P_{90})\,\dfrac{\theta-90^\circ}{90^\circ}, & 90^\circ < \theta \le 180^\circ
\end{cases}
\tag{4}
```

El resultado se redondea al microsegundo entero (`lroundf`), igual que en el sketch de calibración. La pendiente de cada tramo es:

```math
k_1 = \frac{P_{90}-P_0}{90^\circ}, \qquad k_2 = \frac{P_{180}-P_{90}}{90^\circ}
\tag{5}
```

* Hombro: $k_1 = -9{,}89$ µs/° y $k_2 = -11{,}44$ µs/°; codo: $k_1 = -10{,}22$ µs/° y $k_2 = -11{,}22$ µs/° (calculado). El signo negativo indica que **ambos servos están invertidos** (0° → 2500 µs) y la diferencia entre tramos, que los 90° no caen en el punto medio del recorrido; por eso no sirve un `map` lineal de dos puntos.
* Un paso de acción del MDP (5°) equivale a entre 49,4 µs y 57,2 µs de pulso, según el servo y el tramo (calculado).
* El redondeo al microsegundo produce un error máximo de 0,5 µs, equivalente a 0,051° en el tramo menos pendiente (calculado), despreciable frente al paso de 5°.
* El temporizador de 16 bits del LEDC tiene una resolución de 20 ms/2¹⁶ ≈ 0,305 µs ≈ 0,031° en el tramo menos pendiente (calculado a partir del README de ESP32Servo).

La resolución electrónica es, por tanto, mucho más fina que la del MDP. La precisión real del brazo está limitada por la zona muerta y la holgura de los engranajes del SG90, que solo pueden caracterizarse experimentalmente (P-1).

***Tabla 4.*** *Parámetros de los servos.*

| Parámetro | Valor | Tipo de valor | Estado |
| :--- | :--- | :--- | :--- |
| Frecuencia PWM | 50 Hz | Nominal (`setPeriodHertz(50)`) | implementado |
| Pulsos del hombro a 0°/90°/180° (`servo_hombro_pulsos_us`) | 2500 / 1610 / 580 µs | Medido por la propietaria (D-14), sin incertidumbre registrada | aprobado |
| Pulsos del codo a 0°/90°/180° (`servo_codo_pulsos_us`) | 2500 / 1580 / 570 µs | Medido por la propietaria (D-14), sin incertidumbre registrada | aprobado |
| Offsets del hombro y del codo | 0° / 0° | Nominal | provisional |
| Inversión del codo | no | Nominal | provisional |
| Rango articular q1 / q2 | 0–180° / 0–150° | Nominal (`articulaciones` en `robot_params.json`) | provisional |
| Tiempo de asentamiento | 150 ms | Supuesto | provisional (P-2) |

### 4.3 Saturación y nivel lógico

La función `Robot::escribir` satura cada ángulo al rango articular antes de convertirlo en pulso, y las funciones `Robot::anguloServo*` lo limitan de nuevo a 0–180°. Así, ningún error del agente ni del operador puede ordenar un ángulo fuera de los topes.

El GPIO del ESP32 entrega pulsos de 3,3 V, mientras que el servo se alimenta a 5 V. En la práctica, el SG90 suele reconocer pulsos de 3,3 V, pero el fabricante no especifica el umbral de entrada. Esto debe comprobarse en el montaje (P-1). Si fallara, haría falta un adaptador de nivel, lo que constituiría una decisión de diseño nueva.

---

## 5. Detección óptica

### 5.1 Principio

La resistencia de una LDR de CdS disminuye al aumentar la iluminación. Cuando la punta del eslabón 2 queda sobre el botón, la LDR recibe la luz del LED y su resistencia baja; el ESP32 mide esa variación con un divisor de tensión y el ADC. Para que la luz ambiente no se confunda con la del LED, la medición es **diferencial**: se lee la LDR con el LED apagado y después con el LED encendido, y solo se usa la diferencia (§5.7).

### 5.2 Divisor de tensión

<a id="fig3"></a>
![Figura 3. Divisor de la LDR](figuras/fig3_divisor_ldr.svg)

***Figura 3.*** *Divisor de tensión. La LDR va hacia 3,3 V y R1 hacia tierra; el nodo N1 se conecta a GPIO34 (ADC1, solo entrada).*

Con la LDR en la rama superior, la tensión del nodo N1 es:

```math
V_{N1} = V_{CC}\,\frac{R_1}{R_1 + R_{\mathrm{LDR}}}, \qquad V_{CC} = 3{,}3\ \mathrm{V}
\tag{6}
```

Con esta disposición, más luz implica menor R_LDR, mayor V_N1 y una lectura más alta del ADC, como indica el comentario de [`robot.cpp`](../06_firmware/BrazoQLearning/robot.cpp). Se usa el pin 3V3, y no 5 V, porque la entrada del ADC no debe superar la tensión de alimentación del ESP32. El pin pertenece al ADC1, porque el ADC2 queda inutilizable cuando el WiFi está activo.

### 5.3 Resistencia fija óptima: deducción de R\* = √(R_on · R_off)

Sean $R_{on}$ la resistencia de la LDR con el LED encendido y la punta sobre el botón, y $R_{off}$ su resistencia con el LED apagado (solo luz ambiente), con $R_{on} < R_{off}$. La señal útil es la diferencia de tensión entre ambos estados:

```math
\Delta V(R_1) = V_{CC}\left[\frac{R_1}{R_1+R_{on}} - \frac{R_1}{R_1+R_{off}}\right]
\tag{7}
```

$\Delta V$ tiende a cero tanto cuando $R_1 \to 0$ como cuando $R_1 \to \infty$, de modo que tiene un máximo interior. Al derivar e igualar a cero:

```math
\frac{d\,\Delta V}{dR_1} = V_{CC}\left[\frac{R_{on}}{(R_1+R_{on})^2} - \frac{R_{off}}{(R_1+R_{off})^2}\right] = 0
\tag{8}
```

Al desarrollar $R_{on}(R_1+R_{off})^2 = R_{off}(R_1+R_{on})^2$, los términos cruzados $2R_1R_{on}R_{off}$ se cancelan y queda $R_1^2(R_{on}-R_{off}) = R_{on}R_{off}(R_{on}-R_{off})$. Como $R_{on} \ne R_{off}$:

```math
R_1^{*} = \sqrt{R_{on}\,R_{off}}
\tag{9}
```

La resistencia óptima es la **media geométrica** de las dos resistencias de la LDR. Al sustituir (9) en (7) se obtiene la señal máxima:

```math
\Delta V_{\max} = V_{CC}\,\frac{\sqrt{R_{off}}-\sqrt{R_{on}}}{\sqrt{R_{off}}+\sqrt{R_{on}}}
\tag{10}
```

$R_{on}$ y $R_{off}$ dependen de la distancia entre el LED y la LDR, del capuchón y de la luz del laboratorio, y **todavía no se han medido**. La tabla 5 evalúa tres escenarios hipotéticos para mostrar la sensibilidad del diseño.

***Tabla 5.*** *Resistencia óptima y señal en escenarios hipotéticos (teórico y calculado; las resistencias de la LDR no son medidas).*

| Escenario | R_off | R_on | R\* | E12 más cercano | ΔV con R\* | ΔV con R1 = 4,7 kΩ | Δ en cuentas con R1 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A: ambiente brillante | 8 kΩ | 2 kΩ | 4,0 kΩ | 3,9 kΩ | 1,10 V | 1,09 V | 1445 |
| B: ambiente de interior | 20 kΩ | 3 kΩ | 7,7 kΩ | 8,2 kΩ | 1,46 V | 1,39 V | 1832 |
| C: ambiente tenue | 100 kΩ | 5 kΩ | 22,4 kΩ | 22 kΩ | 2,09 V | 1,45 V | 1916 |

El máximo de (7) es plano: en los escenarios A y B, R1 = 4,7 kΩ pierde menos del 5 % de la señal respecto al óptimo, y solo en un ambiente muy oscuro conviene una resistencia mayor. Por eso R1 sigue siendo **provisional** hasta medir $R_{on}$ y $R_{off}$ (P-4) y aplicar la ecuación (9).

### 5.4 Conversión analógica-digital

El firmware configura el ADC con 12 bits (`analogReadResolution(12)`) y una atenuación de 11 dB (`analogSetPinAttenuation(PIN_LDR, ADC_11db)`). En el modelo ideal lineal:

```math
n = \operatorname{round}\!\left(\frac{V_{N1}}{V_{FS}}\,4095\right), \qquad \mathrm{LSB} = \frac{V_{FS}}{4096}
\tag{11}
```

* Con $V_{FS} = 3{,}3$ V, el LSB es ≈ 0,81 mV; con $V_{FS} \approx 3{,}1$ V, ≈ 0,76 mV (calculado). El valor de $V_{FS}$ con 11 dB es una **referencia por verificar** en la documentación de Espressif.
* El ADC del ESP32 no es lineal en los extremos de su rango, y la documentación de ESP-IDF recomienda un intervalo de entrada menor que el fondo de escala (referencia por verificar). En los escenarios de la tabla 5, V_N1 alcanza 2,3 V con el LED encendido, por lo que conviene comprobar la linealidad en el montaje.

Para reducir el ruido, `Robot::leerLDR` promedia N = 8 lecturas. Si el ruido es blanco, con desviación σ por lectura:

```math
\sigma_{\bar n} = \frac{\sigma}{\sqrt{N}}, \qquad \sigma_{\Delta} = \sqrt{2}\,\frac{\sigma}{\sqrt{N}} = 0{,}5\,\sigma \quad (N = 8)
\tag{12}
```

La división entera del promedio introduce un truncamiento de hasta una cuenta, despreciable frente al umbral de 400 cuentas.

### 5.5 Tiempo de respuesta de la LDR

Las LDR de CdS responden en decenas de milisegundos (referencia por verificar en la hoja de datos de la GL5528). El firmware espera `LDR_ESPERA_LED_MS` = 15 ms después de cada cambio del LED antes de promediar. Si esa espera fuera menor que el tiempo de subida de la LDR, la lectura con el LED encendido no habría alcanzado su valor final y Δ quedaría **subestimado**, de modo que el agente podría no detectar una llegada real. El propio comentario del código («la LDR tarda decenas de ms en responder») sugiere que 15 ms podría ser insuficiente. Esta inconsistencia se resuelve con el procedimiento P-3 (Anexo A).

### 5.6 LED del botón

<a id="fig4"></a>
![Figura 4. LED del botón](figuras/fig4_led.svg)

***Figura 4.*** *Circuito del LED. GPIO25 activa el LED rojo D1 a través de R2; N2 es el nodo entre R2 y el ánodo.*

```math
I_{LED} = \frac{V_{OH} - V_F}{R_2}
\tag{13}
```

```math
P_{R2} = I_{LED}^{2}\,R_2, \qquad P_{LED} = V_F\,I_{LED}
\tag{14}
```

Con $V_{OH} = 3{,}3$ V (salida ideal), $V_F = 2{,}0$ V (valor típico supuesto para un LED rojo) y R2 = 150 Ω, se obtienen I ≈ 8,67 mA, P_R2 ≈ 11,3 mW y P_LED ≈ 17,3 mW (calculado). Si $V_F$ varía entre 1,8 V y 2,2 V, la corriente queda entre 10,0 mA y 7,3 mA. La resistencia interna del GPIO reduce la corriente real, y la potencia en R2 es muy inferior a 1/4 W. La corriente máxima por GPIO del ESP32 es una referencia por verificar en la hoja de datos.

### 5.7 Detección diferencial y umbral

`Robot::medirDiferencial` toma dos promedios y calcula:

```math
\Delta = n_{on} - n_{off}, \qquad \text{llegada} \iff \Delta \ge U, \qquad U = \texttt{LDR\_UMBRAL\_DELTA} = 400
\tag{15}
```

Si Δ sigue una distribución aproximadamente normal, con media μ₀ lejos del botón, media μ₁ sobre el botón y dispersión σ_Δ (ruido más deriva de la luz ambiente), las probabilidades de error son:

```math
P_{FP} = Q\!\left(\frac{U-\mu_0}{\sigma_\Delta}\right), \qquad P_{FN} = Q\!\left(\frac{\mu_1-U}{\sigma_\Delta}\right), \qquad Q(x) = \tfrac{1}{2}\operatorname{erfc}\!\left(\tfrac{x}{\sqrt{2}}\right)
\tag{16}
```

Si σ_Δ es igual en ambos casos, el umbral que iguala los dos errores es el punto medio:

```math
U^{*} = \frac{\mu_0 + \mu_1}{2}
\tag{17}
```

***Tabla 6.*** *Probabilidad de falso positivo (FP) y de falso negativo (FN) con U = 400, μ₀ = 0 y el escenario B (μ₁ = 1832 cuentas). Calculado con dispersiones supuestas.*

| σ_Δ [cuentas] | P_FP | P_FN |
| ---: | ---: | ---: |
| 50 | 6,2 × 10⁻¹⁶ | < 10⁻⁹⁹ |
| 100 | 3,2 × 10⁻⁵ | < 10⁻⁴⁰ |
| 200 | 2,3 × 10⁻² | 4,0 × 10⁻¹³ |
| 400 | 1,6 × 10⁻¹ | 1,7 × 10⁻⁴ |

De la tabla y del modelo se desprende lo siguiente:

* El ruido electrónico del ADC (σ de decenas de cuentas, reducido a la mitad por la ec. 12) no limita la detección.
* El umbral de 400 queda muy por debajo del punto medio U* ≈ 916 del escenario B, lo que favorece los falsos positivos si la deriva del ambiente o la luz dispersa elevan μ₀.
* El modelo no representa el efecto dominante: Δ disminuye de forma **continua** con la distancia lateral entre la LDR y el LED. En la práctica, el umbral fija el **radio efectivo de detección**, que debe ser comparable con la tolerancia de 5 mm de la simulación y solo puede obtenerse midiendo Δ en función de la distancia (P-5).
* Las consecuencias para el aprendizaje son asimétricas. Un falso positivo entrega +100 en un estado incorrecto y sesga la política aprendida; un falso negativo solo obliga al agente a seguir explorando.

---

## 6. Esquema eléctrico completo

<a id="fig5"></a>
![Figura 5. Esquema eléctrico completo](figuras/fig5_esquema_completo.svg)

***Figura 5.*** *Esquema eléctrico completo con etiquetas de red: los puntos con la misma etiqueta están unidos eléctricamente. Bloques: A, alimentación y servos; B, divisor de la LDR; C, LED del botón.*

La conectividad del esquema se define en una lista de redes que el script de figuras verifica antes de dibujar: cada red tiene al menos dos terminales, ningún terminal pertenece a dos redes y todos los GPIO configurados están conectados. Además, el script comprueba que cada componente de dos terminales empieza y termina exactamente en sus nodos.

***Tabla 7.*** *Lista de redes (netlist) del esquema completo.*

| Red | Terminales |
| :--- | :--- |
| +5V_SERVO | V1.+, C1.+, C2.1, J1.V+, J2.V+ |
| GND | V1.−, C1.−, C2.2, J1.GND, J2.GND, U1.GND, R1.2, D1.K |
| +3V3 | U1.3V3, LDR1.1 |
| PWM_HOMBRO | U1.GPIO18, J1.SIG |
| PWM_CODO | U1.GPIO19, J2.SIG |
| LED_ON | U1.GPIO25, R2.1 |
| N2 | R2.2, D1.A |
| LDR_ADC (N1) | U1.GPIO34, LDR1.2, R1.1 |

***Tabla 8.*** *Conexiones del ESP32 DevKit V1.*

| Pin | Red | Conecta a | Dirección | Observación |
| :--- | :--- | :--- | :--- | :--- |
| GPIO18 | PWM_HOMBRO | Señal (naranja) de J1 | Salida | PWM de 50 Hz por LEDC |
| GPIO19 | PWM_CODO | Señal (naranja) de J2 | Salida | PWM de 50 Hz por LEDC |
| GPIO25 | LED_ON | R2 → ánodo de D1 | Salida | Digital |
| GPIO34 | LDR_ADC | Nodo N1 (LDR1–R1) | Entrada | ADC1; pin solo de entrada, sin resistencias internas de *pull-up* (referencia por verificar) |
| 3V3 | +3V3 | Extremo superior de LDR1 | Alimentación | Solo para el divisor |
| GND | GND | R1, cátodo de D1, GND de la fuente | Referencia | Tierra común obligatoria |
| USB | — | PC | Alimentación y datos | 5 V del USB y puerto serie |

Los pines de configuración del arranque (*strapping*) del ESP32 son GPIO0, 2, 5, 12 y 15, de modo que ninguno de los pines usados interfiere con el arranque (referencia por verificar en la hoja de datos).

### 6.1 Cableado por el brazo y el botón

* **LDR:** dos hilos flexibles desde la punta a lo largo del eslabón 2, con una curva de holgura en el codo que permita todo el giro de 0° a 150° sin tensar el cable ni frenar el servo.
* **Capuchón:** un tubo corto y opaco alrededor de la LDR, abierto solo hacia el tablero, reduce la luz lateral y aumenta el contraste (disminuye μ₀ en la ec. 16).
* **Botón:** dos hilos desde el ESP32 hasta el LED, con longitud suficiente para alcanzar las cuatro posiciones sin cruzar la zona de barrido del brazo.
* **Servos:** el cable del codo viaja con el eslabón 1 y no debe rozar la base en todo el rango del hombro.

### 6.2 Verificación antes de energizar

- [ ] GND de la fuente unido al GND del ESP32.
- [ ] Cables rojos de los servos al +5 V de la fuente, **no** al ESP32.
- [ ] C1 con la polaridad correcta (franja = negativo, a GND).
- [ ] LDR1 conectada al pin **3V3**, no a 5 V.
- [ ] R2 en serie con el LED.
- [ ] Con el multímetro: 5 V en el riel de los servos y 0 V entre las dos tierras.
- [ ] Brazo en una posición segura: al arrancar, el firmware lo lleva a la pose inicial (90°, 150°).

---

## 7. Arquitectura del firmware

### 7.1 Estructura de archivos

La carpeta [`06_firmware/BrazoQLearning/`](../06_firmware/BrazoQLearning/) es a la vez el *sketch* de Arduino y el directorio fuente de PlatformIO (`src_dir` en [`platformio.ini`](../06_firmware/platformio.ini)), de modo que no hay código duplicado.

```text
06_firmware/
├── BrazoQLearning/
│   ├── BrazoQLearning.ino       programa principal: setup, loop, comandos, episodio, evaluación
│   ├── config.h                 GENERADO desde config/robot_params.json (no editar)
│   ├── entorno.h / .cpp         MDP: estados, transiciones, recompensa, cinemática directa (C++ puro)
│   ├── agente.h / .cpp          tabla Q, ε-greedy, regla de actualización, xorshift32 (C++ puro)
│   ├── robot.h / .cpp           servos (ESP32Servo), LED y ADC de la LDR (Arduino)
│   └── almacenamiento.h / .cpp  tablas Q en flash con LittleFS (Arduino)
├── test/paridad/paridad.cpp     prueba de paridad C++ ↔ Python (se compila con g++ en el PC)
├── platformio.ini               entorno esp32dev, LittleFS, dependencia ESP32Servo
├── construir_guia.py            genera la guía explicada 06_firmware/README.md
└── README.md                    guía del código por secciones
```

<a id="fig6"></a>
![Figura 6. Arquitectura del firmware](figuras/fig6_arquitectura_firmware.svg)

***Figura 6.*** *Módulos del firmware y sus dependencias. `entorno` y `agente` no dependen de Arduino, lo que permite compilarlos en el PC y compararlos con la simulación en Python.*

***Tabla 9.*** *Responsabilidad de cada archivo.*

| Archivo | Contenido real | Depende de |
| :--- | :--- | :--- |
| [`BrazoQLearning.ino`](../06_firmware/BrazoQLearning/BrazoQLearning.ino) | `setup`, `loop`, `ejecutar` (comandos serie), `episodioEntrenamiento`, `evaluar`, `ayuda`, `estado`, `revisarParada`, `buscarObjetivo`, `fin` | todos los módulos |
| [`entorno.h`](../06_firmware/BrazoQLearning/entorno.h) / [`.cpp`](../06_firmware/BrazoQLearning/entorno.cpp) | `struct Estado`, `struct ResultadoPaso`, `class Entorno` (`reset`, `estadoInicial`, `cinematicaDirecta`, `distancia`, `potencial`, `siguiente`, `completar`, `indicePlano`, `q1`, `q2`) | `config.h` |
| [`agente.h`](../06_firmware/BrazoQLearning/agente.h) / [`.cpp`](../06_firmware/BrazoQLearning/agente.cpp) | `class Aleatorio` (xorshift32), `class AgenteQ` (`Q[4][1147][4]`, `episodios`, `epsilon`, `accionGreedy`, `elegirAccion`, `actualizar`, `borrar`, `sembrar`), `BYTES_TABLA` | `config.h` |
| [`robot.h`](../06_firmware/BrazoQLearning/robot.h) / [`.cpp`](../06_firmware/BrazoQLearning/robot.cpp) | `struct LecturaLDR`, `class Robot` (`iniciar`, `moverA`, `moverSuave`, `escribir`, `pulsoUs`, `anguloServoHombro`, `anguloServoCodo`, `leerLDR`, `medirDiferencial`, `detectaObjetivo`, `led`, `soltar`) | Arduino, ESP32Servo |
| [`almacenamiento.h`](../06_firmware/BrazoQLearning/almacenamiento.h) / [`.cpp`](../06_firmware/BrazoQLearning/almacenamiento.cpp) | `iniciarAlmacenamiento`, `guardarTabla`, `cargarTabla`, `borrarTablaGuardada`; archivos `/q_P1.bin` a `/q_P4.bin` con cabecera (magia `0x51544231`, huella de configuración, episodios) | Arduino, LittleFS |
| [`config.h`](../06_firmware/BrazoQLearning/config.h) | Constantes generadas por [`generar_config_h.py`](../04_modelado/scripts/generar_config_h.py), con la huella `CONFIG_HUELLA` | — |

### 7.2 Memoria

La tabla Q ocupa $4 \times 1147 \times 4 \times 4\ \mathrm{B} = 73\,408$ B (71,7 KiB, calculado) y se declara como miembro de un objeto global, es decir, en memoria estática y no en la pila. Para guardarla no basta la partición NVS por defecto (0x5000 = 20 KiB); por eso se usa LittleFS sobre la partición de datos de la tabla por defecto de arduino-esp32 (0x160000 ≈ 1,375 MiB) [1]. El firmware escribe en flash cada 10 episodios y al terminar un entrenamiento, nunca en cada paso, para no desgastar la memoria. Según el resumen de compilación de PlatformIO en la integración continua (ejecución 46782611768), el binario usa 97 372 B de RAM estática (29,7 % de 327 680 B) y 367 339 B de flash de programa (28,0 % de 1 310 720 B). Son valores del compilador: no incluyen el montón (*heap*) que se consume en ejecución, que solo puede medirse en la placa con el comando `estado` (P-7).

### 7.3 Fragmentos del código

<details>
<summary>Conversión de ángulo a pulso y saturación (<code>robot.cpp</code>, líneas 28–41)</summary>

Fuente: [`robot.cpp#L28-L41`](../06_firmware/BrazoQLearning/robot.cpp#L28-L41)

```cpp
// Ángulo del servo (0–180°) -> ancho de pulso [us], lineal por tramos entre los pulsos calibrados
// para 0°, 90° y 180° (p[0], p[1], p[2]); D-14, calibración de la propietaria.
int Robot::pulsoUs(const int p[3], int angulo_servo) const {
  float a = constrain(angulo_servo, 0, 180);
  float pulso = (a <= 90.0f) ? p[0] + (p[1] - p[0]) * a / 90.0f
                             : p[1] + (p[2] - p[1]) * (a - 90.0f) / 90.0f;
  return static_cast<int>(lroundf(pulso));       // misma fórmula que SERVOS1Y2JUNTAS.ino
}
void Robot::escribir(int q1, int q2) {
  // Saturación por software: nunca se ordena un ángulo fuera del rango articular
  q1_ = constrain(q1, Q1_MIN, Q1_MAX);
  q2_ = constrain(q2, Q2_MIN, Q2_MAX);
  hombro_.writeMicroseconds(pulsoUs(PULSOS_HOMBRO_US, anguloServoHombro(q1_)));
  codo_.writeMicroseconds(pulsoUs(PULSOS_CODO_US, anguloServoCodo(q2_)));
}
```
</details>

<details>
<summary>Medición diferencial de la LDR (<code>robot.cpp</code>, líneas 72–90)</summary>

Fuente: [`robot.cpp#L72-L90`](../06_firmware/BrazoQLearning/robot.cpp#L72-L90)

```cpp
LecturaLDR Robot::medirDiferencial() {
  LecturaLDR l;
  led(false);
  delay(LDR_ESPERA_LED_MS);                       // la LDR tarda decenas de ms en responder
  l.apagado = leerLDR();
  led(true);
  delay(LDR_ESPERA_LED_MS);
  l.encendido = leerLDR();
  led(false);
  l.delta = l.encendido - l.apagado;
  return l;
}

bool Robot::detectaObjetivo(LecturaLDR* lectura) {
  LecturaLDR l = medirDiferencial();
  if (lectura) *lectura = l;
  return l.delta >= LDR_UMBRAL_DELTA;
}
```
</details>

<details>
<summary>Lazo de un episodio en el robot real (<code>BrazoQLearning.ino</code>, líneas 61–74)</summary>

Fuente: [`BrazoQLearning.ino#L61-L74`](../06_firmware/BrazoQLearning/BrazoQLearning.ino#L61-L74)

```cpp
  while (true) {
    const int s = Entorno::indicePlano(entorno.estado());
    const int a = agente.elegirAccion(objetivo, s, eps);          // 1) elegir acción
    bool fuera = false;
    const Estado s_sig = entorno.siguiente(a, fuera);             // 2) pose resultante
    if (!fuera) robot.moverA(Entorno::q1(s_sig), Entorno::q2(s_sig));   //    mover el brazo real
    const bool ldr = robot.detectaObjetivo(&lectura);            // 3) ¿la LDR ve el LED?
    r = entorno.completar(s_sig, fuera, ldr, MODO_EXITO);        // 4) recompensa y fin
    agente.actualizar(objetivo, s, a, r.recompensa, Entorno::indicePlano(r.s), r.terminado);  // 5) aprender
    G += r.recompensa;
    choques += r.fuera;
    revisarParada();
    if (r.terminado || r.truncado || detener) break;
  }
```
</details>

<details>
<summary>Validación de la tabla guardada (<code>almacenamiento.cpp</code>, líneas 30–42)</summary>

Fuente: [`almacenamiento.cpp#L30-L42`](../06_firmware/BrazoQLearning/almacenamiento.cpp#L30-L42)

```cpp
bool cargarTabla(AgenteQ& agente, int objetivo) {
  File f = LittleFS.open(ruta(objetivo), "r");
  if (!f) return false;
  Cabecera c;
  bool ok = f.read(reinterpret_cast<uint8_t*>(&c), sizeof(c)) == sizeof(c) && c.magia == MAGIA &&
            strncmp(c.huella, CONFIG_HUELLA, sizeof(c.huella) - 1) == 0;   // misma configuración
  if (ok) ok = f.read(reinterpret_cast<uint8_t*>(agente.Q[objetivo]), BYTES_TABLA) == BYTES_TABLA;
  f.close();
  if (ok) agente.episodios[objetivo] = c.episodios;
  else agente.borrar(objetivo);           // tabla inválida o de otra configuración: empezar de cero
  return ok;
}
```
</details>

La explicación detallada de todo el código está en la guía [`06_firmware/README.md`](../06_firmware/README.md).

---

## 8. Integración hardware-software

<a id="fig7"></a>
![Figura 7. Interacción agente-hardware](figuras/fig7_interaccion_agente_hardware.svg)

***Figura 7.*** *Un paso de interacción entre el agente y el hardware durante el entrenamiento (`episodioEntrenamiento`). El agente no usa cinemática inversa: elige incrementos articulares de ±5° y aprende a partir de la recompensa.*

### 8.1 Trazabilidad de componentes

***Tabla 10.*** *Trazabilidad entre componente, código y prueba.*

| Componente | GPIO | Señal | Archivo de implementación | Función | Configuración | Prueba asociada |
| :--- | :---: | :--- | :--- | :--- | :--- | :--- |
| Servo del hombro J1 | 18 | PWM 50 Hz | [`robot.cpp`](../06_firmware/BrazoQLearning/robot.cpp) | `Robot::iniciar`, `escribir`, `pulsoUs`, `anguloServoHombro` | `PIN_SERVO_HOMBRO`, `PULSOS_HOMBRO_US`, `OFFSET_HOMBRO_DEG` | P-1, comando `ir` |
| Servo del codo J2 | 19 | PWM 50 Hz | [`robot.cpp`](../06_firmware/BrazoQLearning/robot.cpp) | `Robot::iniciar`, `escribir`, `pulsoUs`, `anguloServoCodo` | `PIN_SERVO_CODO`, `PULSOS_CODO_US`, `OFFSET_CODO_DEG`, `INVERTIR_CODO` | P-1, comando `ir` |
| LDR1 + R1 | 34 | Analógica (ADC1) | [`robot.cpp`](../06_firmware/BrazoQLearning/robot.cpp) | `Robot::leerLDR`, `medirDiferencial`, `detectaObjetivo` | `PIN_LDR`, `LDR_MUESTRAS`, `LDR_ESPERA_LED_MS`, `LDR_UMBRAL_DELTA` | P-3, P-4, P-5, comando `ldr` |
| LED D1 + R2 | 25 | Digital | [`robot.h`](../06_firmware/BrazoQLearning/robot.h) | `Robot::led` | `PIN_LED_BOTON` | P-5, comando `ldr` |
| Puerto USB | UART0 | Serie, 115 200 baudios | [`BrazoQLearning.ino`](../06_firmware/BrazoQLearning/BrazoQLearning.ino) | `setup`, `loop`, `ejecutar` | `monitor_speed` en `platformio.ini` | [`registrar_serial.py`](../07_validacion/registrar_serial.py) |
| Flash interna | — | LittleFS | [`almacenamiento.cpp`](../06_firmware/BrazoQLearning/almacenamiento.cpp) | `guardarTabla`, `cargarTabla` | `board_build.filesystem = littlefs`, `GUARDAR_CADA_EPISODIOS` | comandos `guardar` y `cargar` |
| Fuente V1, C1, C2 | — | 5 V | — (sin código) | — | `fuente_servos`, `c_desacoplo_uF`, `c_ceramico_nF` | P-0, P-6 |

***Tabla 11.*** *Trazabilidad entre parámetro físico y código. Fuente de todos los valores: [`config/robot_params.json`](../config/robot_params.json).*

| Parámetro físico | Variable en el código | Valor | Unidad | Archivo de configuración | Estado |
| :--- | :--- | :---: | :---: | :--- | :--- |
| Pin del servo del hombro | `PIN_SERVO_HOMBRO` | 18 | — | `hardware.pin_servo_hombro` | provisional |
| Pin del servo del codo | `PIN_SERVO_CODO` | 19 | — | `hardware.pin_servo_codo` | provisional |
| Pin de la LDR | `PIN_LDR` | 34 | — | `hardware.pin_ldr` | provisional |
| Pin del LED | `PIN_LED_BOTON` | 25 | — | `hardware.pin_led_boton` | provisional |
| Pulsos del hombro (0°/90°/180°) | `PULSOS_HOMBRO_US` | 2500 / 1610 / 580 | µs | `hardware.servo_hombro_pulsos_us` | aprobado (D-14) |
| Pulsos del codo (0°/90°/180°) | `PULSOS_CODO_US` | 2500 / 1580 / 570 | µs | `hardware.servo_codo_pulsos_us` | aprobado (D-14) |
| Offset del hombro | `OFFSET_HOMBRO_DEG` | 0 | ° | `hardware.offset_hombro_deg` | provisional |
| Offset del codo | `OFFSET_CODO_DEG` | 0 | ° | `hardware.offset_codo_deg` | provisional |
| Inversión del codo | `INVERTIR_CODO` | false | — | `hardware.invertir_codo` | provisional |
| Tiempo de asentamiento | `TIEMPO_ASENTAMIENTO_MS` | 150 | ms | `hardware.tiempo_asentamiento_ms` | provisional |
| Muestras por promedio | `LDR_MUESTRAS` | 8 | — | `hardware.ldr_muestras` | provisional |
| Espera tras conmutar el LED | `LDR_ESPERA_LED_MS` | 15 | ms | `hardware.ldr_espera_led_ms` | provisional |
| Umbral de detección | `LDR_UMBRAL_DELTA` | 400 | cuentas | `hardware.ldr_umbral_delta` | provisional |
| Criterio de llegada | `MODO_EXITO` | 1 (LDR) | — | `hardware.modo_exito` | aprobado |
| Frecuencia de guardado | `GUARDAR_CADA_EPISODIOS` | 10 | episodios | `hardware.guardar_cada_episodios` | provisional |
| Tolerancia de llegada por cinemática directa | `TOLERANCIA_MM` | 5 | mm | `entorno.tolerancia_exito_mm` | provisional |
| Resistencia del divisor | — (sin uso en el código) | 4700 | Ω | `hardware.r_divisor_ohm` | provisional |
| Resistencia del LED | — (sin uso en el código) | 150 | Ω | `hardware.r_led_ohm` | aprobado |
| Capacitor electrolítico | — (sin uso en el código) | 1000 | µF | `hardware.c_desacoplo_uF` | provisional |
| Capacitor cerámico | — (sin uso en el código) | 100 | nF | `hardware.c_ceramico_nF` | provisional |
| Resolución del ADC | `analogReadResolution(12)` | 12 | bit | fijo en [`robot.cpp`](../06_firmware/BrazoQLearning/robot.cpp) | implementado |
| Atenuación del ADC | `ADC_11db` | 11 | dB | fijo en [`robot.cpp`](../06_firmware/BrazoQLearning/robot.cpp) | implementado |
| Frecuencia PWM | `setPeriodHertz(50)` | 50 | Hz | fijo en [`robot.cpp`](../06_firmware/BrazoQLearning/robot.cpp) | implementado |

### 8.2 Flujo de ejecución

La tabla 12 distingue lo que **está implementado** en el código actual de lo que **está previsto** pero todavía no existe o no se ha ejecutado en el robot.

***Tabla 12.*** *Flujo de ejecución completo.*

| Paso | Acción | Dónde | Estado |
| :---: | :--- | :--- | :--- |
| 1 | Energizar: USB al ESP32 y fuente de 5 V a los servos, con tierra común | Hardware (§6.2) | Previsto; montaje eléctrico sin verificar |
| 2 | Abrir el puerto serie a 115 200 baudios | `setup` | Implementado |
| 3 | Configurar el LED, el ADC (12 bits, 11 dB) y los servos (50 Hz) y llevar el brazo a (90°, 150°) | `Robot::iniciar` | Implementado |
| 4 | Montar LittleFS (formatea si no existe) | `iniciarAlmacenamiento` | Implementado |
| 5 | Cargar las cuatro tablas Q y descartar las de otra configuración (huella) | `cargarTabla` | Implementado |
| 6 | Validar los parámetros en el arranque (rangos, pines, umbral) | — | **Previsto: no existe en el código** |
| 7 | Sembrar el generador con `esp_random()` e imprimir el estado y la ayuda | `setup`, `estado`, `ayuda` | Implementado |
| 8 | Elegir el objetivo (`objetivo P1…P4`) y colocar a mano el botón en esa posición | `ejecutar` y operador | Implementado (comando) |
| 9 | Iniciar el entrenamiento (`entrenar N`): reiniciar el episodio y volver suavemente a la pose inicial | `episodioEntrenamiento`, `moverSuave` | Implementado |
| 10 | Elegir una acción ε-greedy | `AgenteQ::elegirAccion` | Implementado |
| 11 | Calcular la pose siguiente y mover los servos si no sale del rango (con saturación) | `Entorno::siguiente`, `Robot::moverA` | Implementado |
| 12 | Medir la LDR de forma diferencial y decidir la llegada | `Robot::detectaObjetivo` | Implementado; umbral sin calibrar |
| 13 | Calcular la recompensa (paso, límite, meta, aproximación) y actualizar Q | `Entorno::completar`, `AgenteQ::actualizar` | Implementado; paridad con Python verificada |
| 14 | Al terminar el episodio, emitir la línea `EP` y guardar en flash cada 10 episodios y al final | `episodioEntrenamiento`, `guardarTabla` | Implementado |
| 15 | Evaluar la política greedy (`evaluar`, líneas `TR`) y registrar y analizar los datos en el PC | `evaluar`, `registrar_serial.py` | Implementado; **validación experimental prevista** |

```mermaid
stateDiagram-v2
    [*] --> Arranque: setup()
    Arranque --> Espera: tablas cargadas y semilla
    Espera --> Entrenamiento: entrenar N
    Entrenamiento --> Entrenamiento: paso (Fig. 7)
    Entrenamiento --> Espera: N episodios o parar
    Espera --> Evaluacion: evaluar
    Evaluacion --> Espera: terminado o truncado
    Espera --> Calibracion: ir, ldr, inicio
    Calibracion --> Espera
```

### 8.3 Tiempo por paso

```math
t_{\mathrm{paso}} \approx T_{\mathrm{asent}} + 2\,T_{LED} + 2N\,t_{ADC} = 150 + 2(15) + 16\,t_{ADC}\ \ \mathrm{ms}
\tag{18}
```

Sin contar las conversiones del ADC, que no se han medido, un paso dura unos 180 ms y un episodio truncado de 150 pasos, unos 27 s, sin incluir el regreso a la pose inicial (calculado). Esta cifra fija el costo del entrenamiento en el robot real y justifica entrenar primero en simulación.

---

## 9. Compilación y operación

### 9.1 Estado de verificación

* **PlatformIO (verificado en integración continua).** El flujo [`.github/workflows/firmware.yml`](../.github/workflows/firmware.yml) comprueba que `config.h` está sincronizado con `robot_params.json` y compila con `pio run -e esp32dev`; la ejecución más reciente (46782611768, 2026-12-02) terminó correctamente. Un intento de compilación local durante la redacción de este documento no pudo completarse porque la red del entorno de trabajo impidió descargar la plataforma `espressif32`. Compilar, además, no equivale a funcionar en la placa.
* **Arduino IDE (no verificado).** La carpeta tiene la estructura de un *sketch* y el código usa solo la API de Arduino-ESP32, ESP32Servo y LittleFS, pero el procedimiento **no se ha ejecutado** en Arduino IDE. Hasta verificarlo, PlatformIO es el único método comprobado.
* **Versiones.** `platformio.ini` no fija la versión de la plataforma `espressif32`, y ESP32Servo se declara como `^3.0.0`. Una actualización de la plataforma podría cambiar el resultado de la compilación (Anexo A).

### 9.2 Comandos

Regenerar `config.h` después de cambiar `robot_params.json`:

```bash
python3 04_modelado/scripts/generar_config_h.py
```

Compilar, cargar y abrir el monitor serie (desde `06_firmware/`):

```bash
cd 06_firmware
```

```bash
pio run -e esp32dev
```

```bash
pio run -e esp32dev -t upload
```

```bash
pio device monitor
```

Pruebas en el PC, incluidas la paridad C++ ↔ Python y la sincronía de `config.h`:

```bash
python3 -m pytest -q 05_simulacion/tests
```

Registrar una sesión experimental (ejemplo tomado del propio script):

```bash
python3 07_validacion/registrar_serial.py --puerto /dev/ttyUSB0 --etiqueta ldr_P1 "ir 105 60" "ldr 50"
```

### 9.3 Comandos serie del firmware

***Tabla 13.*** *Comandos implementados en `ejecutar` (cada respuesta termina con la línea `FIN`).*

| Comando | Efecto |
| :--- | :--- |
| `objetivo P1\|P2\|P3\|P4` | Selecciona el objetivo activo |
| `entrenar N` | Ejecuta N episodios de entrenamiento; `parar` los interrumpe entre pasos |
| `evaluar` | Recorrido greedy (ε = 0); imprime líneas `TR,q1,q2` |
| `ir Q1 Q2` | Mueve el brazo a esos ángulos (calibración) |
| `inicio` | Vuelve a la pose inicial |
| `ldr [N]` | N mediciones diferenciales: `LDR,apagado,encendido,delta,q1,q2` |
| `guardar` / `cargar` / `borrar` | Tabla Q del objetivo activo en flash |
| `semilla N` | Semilla del generador aleatorio |
| `soltar` | Desconecta los servos |
| `estado` / `ayuda` | Versión, huella de configuración, episodios, ε, pose y RAM libre / lista de comandos |

Formato de la línea de episodio: `EP,obj,episodio,pasos,G,exito,eps,dist_fk_mm,ldr_delta,duracion_ms,choques`.

---

## 10. Calibración y validación

**Ningún procedimiento de esta sección se ha realizado todavía.** Cada uno indica qué medir, cómo hacerlo, el criterio de aceptación y dónde se registra el resultado. Los datos crudos se guardan en `07_validacion/datos_crudos/` mediante `registrar_serial.py`. Cada valor medido se escribe en `robot_params.json`, cambiando su estado solo si hay evidencia, y después se regenera `config.h`.

***Tabla 14.*** *Procedimientos de calibración y validación (todos pendientes).*

| Id | Objetivo | Procedimiento | Criterio de aceptación | Registro |
| :--- | :--- | :--- | :--- | :--- |
| P-0 | Verificación eléctrica | Lista de §6.2; continuidad de las tierras; tensión del riel en reposo y con ambos servos en movimiento | 5 V ± 5 % en reposo; sin reinicios del ESP32 al mover los servos | Este documento |
| P-1 | Pulsos (**hecho por la propietaria**, D-14) y offsets de los servos (pendiente) | `ir 90 90`, `ir 0 0`, `ir 180 0`, `ir 90 150`; medir el ángulo con transportador o con una foto con escala, al menos 3 repeticiones | Error ≤ 2,5° (medio paso de acción) en todo el rango | `offset_*`, `invertir_codo` (los pulsos ya están en `servo_*_pulsos_us`) |
| P-2 | Tiempo de asentamiento | Video a cámara lenta de pasos de 5° en ambas articulaciones | `TIEMPO_ASENTAMIENTO_MS` mayor que el tiempo medido, con margen | `tiempo_asentamiento_ms` |
| P-3 | Respuesta temporal de la LDR | Con la punta sobre el botón, repetir `ldr 20` con distintos valores de `ldr_espera_led_ms` (por ejemplo, 15, 30, 60 y 100 ms) | Elegir la espera a partir de la cual Δ deja de aumentar (meseta) | `ldr_espera_led_ms` |
| P-4 | R_on y R_off | Multímetro sobre la LDR desconectada, sobre el botón, con el LED encendido y apagado y con la luz habitual del laboratorio | Aplicar la ec. (9) y elegir el valor E12 más cercano | `r_divisor_ohm` (decisión de la propietaria) |
| P-5 | Δ en función de la distancia y umbral | `ldr 50` sobre cada objetivo y a distancias laterales de 0, 2, 5, 10 y 20 mm, con y sin la luz del cuarto | U entre las dos distribuciones; radio efectivo ≈ tolerancia de 5 mm; FP y FN estimados | `ldr_umbral_delta` |
| P-6 | Corriente de los servos | Amperímetro en serie con la fuente: reposo, movimiento y bloqueo breve | Pico total < 2 A; actualizar la tabla 2 | Este documento |
| P-7 | Memoria en la placa | Comando `estado` después del arranque y tras un entrenamiento | RAM libre estable y sin reinicios | Este documento |

Primeras comprobaciones funcionales, una vez superado P-0:

| Comando | Qué observar |
| :--- | :--- |
| `estado` | Responde con la versión, la huella y la RAM libre |
| `ir 90 90` | Ambos servos se mueven y el codo queda a 90° del eslabón 1 |
| `ldr 20` lejos del botón | Δ pequeño |
| `ldr 20` sobre el botón | Δ claramente mayor que lejos de él |

---

## 11. Referencias

La columna «Estado» indica si la información citada se contrastó directamente con la fuente durante la redacción.

| # | Referencia | Uso en este documento | Estado |
| :---: | :--- | :--- | :--- |
| [1] | Espressif, tabla de particiones por defecto de arduino-esp32, [`tools/partitions/default.csv`](https://raw.githubusercontent.com/espressif/arduino-esp32/refs/heads/master/tools/partitions/default.csv) | NVS 0x5000, datos 0x160000 (§7.2) | Verificada |
| [2] | K. Harrington, J. K. Bennett *et al.*, librería ESP32Servo, [github.com/madhephaestus/ESP32Servo](https://github.com/madhephaestus/ESP32Servo) | Pulsos por defecto 544/2400 µs, límites 500–2500 µs, temporizador de 16 bits, LEDC (§4) | Verificada (README) |
| [3] | Espressif, *ESP32 Series Datasheet*, [espressif.com](https://www.espressif.com/sites/default/files/documentation/esp32_datasheet_en.pdf) | Pines de *strapping*, GPIO34–39 solo de entrada, corriente por GPIO | Por verificar |
| [4] | Espressif, ESP-IDF, *Analog to Digital Converter*, [docs.espressif.com](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/adc_oneshot.html) | Atenuación de 11 dB, rango recomendado, no linealidad, ADC2 con WiFi | Por verificar |
| [5] | Hoja de datos de la fotorresistencia GL5528 (fabricante por confirmar según el lote adquirido) | Resistencia frente a iluminación y tiempo de respuesta | Por verificar |
| [6] | TowerPro, hoja de datos del servo SG90 | Periodo de 20 ms y rango de pulsos; no especifica la corriente | Por verificar |
| [7] | PlatformIO, *Espressif 32 platform*, [docs.platformio.org](https://docs.platformio.org/en/latest/platforms/espressif32.html) | `board_build.filesystem`, entorno `esp32dev` | Por verificar |
| [8] | Enunciado del proyecto *Brazo Robótico Planar de 2 DOF* (material de la asignatura, no publicado en el repositorio) | Hardware y restricciones del proyecto | Consultado |

---

## Anexo A. Inconsistencias y decisiones pendientes

| # | Hallazgo | Riesgo | Acción propuesta |
| :---: | :--- | :--- | :--- |
| A1 | `LDR_ESPERA_LED_MS` = 15 ms puede ser menor que el tiempo de respuesta de la LDR, que el propio comentario del código estima en decenas de ms | Δ subestimado y falsos negativos | P-3 |
| A2 | R1 = 4,7 kΩ se eligió sin medir R_on ni R_off | Señal subóptima en ambientes oscuros (tabla 5) | P-4; decisión de la propietaria |
| A3 | U = 400 está lejos del punto medio teórico y el radio efectivo de detección es desconocido | Falsos positivos y llegadas aceptadas fuera de la tolerancia | P-5 |
| A4 | El comentario de `robot.cpp` atribuye a la atenuación de 11 dB un rango «hasta ~3,1 V»; la linealidad en ese rango no está verificada | Mayor error de conversión en lecturas altas | Verificar [4] y medir |
| A5 | La corriente del SG90 no está especificada; la tabla 2 usa supuestos | Caídas de tensión o reinicios | P-6 |
| A6 | No hay validación de parámetros en el arranque (paso 6 de la tabla 12) | Un `config.h` incoherente solo se detecta al ejecutar | Implementar si la propietaria lo aprueba |
| A7 | El procedimiento de Arduino IDE no está verificado; la guía [`06_firmware/README.md`](../06_firmware/README.md) lo indica así | No poder compilar con la herramienta del enunciado | Verificar en un PC con Arduino IDE |
| A8 | La versión de la plataforma `espressif32` no está fijada y ESP32Servo se declara como `^3.0.0` | Compilaciones no reproducibles | Fijar versiones tras una compilación de referencia |
| A9 | El uso de memoria conocido es solo el estático del compilador (RAM 29,7 %, flash 28,0 %); el montón en ejecución no se ha medido | Desconocer el margen real de memoria | Medir con `estado` en la placa (P-7) |
| A10 | El cuaderno de Colab incluye una copia de `robot_params` sin la sección `hardware` | Divergencia de parámetros | Regenerar el cuaderno desde la fuente única |

---

## Anexo B. Reproducibilidad de figuras y cálculos

Las siete figuras son SVG generados por programa con [schemdraw](https://schemdraw.readthedocs.io/) a partir de `robot_params.json`; no se usaron imágenes generativas. El script [`generar_figuras.py`](generar_figuras.py) verifica la lista de redes (tabla 7) y la geometría de cada componente antes de guardar. Las vistas previas en PNG no se versionan.

```bash
pip install schemdraw matplotlib
```

```bash
python3 03_electronica/generar_figuras.py
```

Todos los valores marcados como «calculado» se reproducen con:

```bash
python3 03_electronica/calculos_electronica.py
```
