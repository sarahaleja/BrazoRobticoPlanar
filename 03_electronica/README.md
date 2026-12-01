# Electrónica del brazo planar 2GDL

**Proyecto:** Agente Q-Learning en un ESP32 · Diseño de Agentes Inteligentes 2026-2 · Universidad del Cauca

---

## Objetivos
* Conectar el **ESP32**, los dos **servos SG90**, la **LDR de la punta** y el **LED del botón** de forma segura y repetible.
* Dimensionar la **alimentación**, el **divisor de la LDR** y la **resistencia del LED** con cálculos explícitos.
* Dejar una lista de **verificaciones antes de energizar** y las **mediciones pendientes** de la calibración.

> 📌 Los valores de este documento son de **diseño (TEÓRICOS)**. Pines, pulsos de los servos, tiempos y umbral de la LDR quedan como **provisionales** en `config/robot_params.json` hasta medirlos en la calibración (etapa G1).
> Cálculos reproducibles: `python3 03_electronica/calculos_electronica.py`.

---

# 1. DESCRIPCIÓN DEL SISTEMA

El ESP32 ejecuta el agente: ordena los ángulos a los dos servos y, después de cada movimiento, mide la luz que recibe la **LDR montada en la punta del eslabón 2**. El **LED está dentro del botón objetivo** y lo enciende el propio ESP32. Así se mide con el LED encendido y apagado, y se resta la luz ambiente.

```mermaid
flowchart LR
  PC["PC (USB)<br/>alimenta el ESP32<br/>y registra los datos"] <-->|USB serial 115200| ESP["ESP32 DevKit"]
  F["Fuente externa<br/>5 V / 2 A"] -->|5 V| SH["Servo hombro SG90"]
  F -->|5 V| SC["Servo codo SG90"]
  ESP -->|PWM GPIO 18| SH
  ESP -->|PWM GPIO 19| SC
  LDR["LDR GL5528<br/>en la punta + Rf"] -->|analógico GPIO 34| ESP
  ESP -->|GPIO 25 + R| LED["LED en el botón objetivo"]
  F -. GND común .- ESP
```

---

# 2. LISTA DE COMPONENTES

| Componente | Cant. | Función | Nota |
| :--- | :---: | :--- | :--- |
| ESP32 DevKit V1 (ESP32-WROOM-32, 30 pines) | 1 | Ejecuta el agente, genera el PWM y lee la LDR | Confirmado |
| Servo SG90 | 2 | Hombro (q1) y codo (q2) | 4,8–6 V, pulso cada 20 ms |
| Fuente DC 5 V / 2 A | 1 | Alimenta solo los servos | Tierra común con el ESP32 |
| LDR GL5528 | 1 | Detecta la luz del LED, en la punta del eslabón 2 | Cara sensible ≈ 5 mm |
| Resistencia fija del divisor (Rf) | 1 | Convierte la resistencia de la LDR en voltaje | **4,7 kΩ** recomendada (sección 5.2) |
| LED rojo de 5 mm | 1 | Fuente de luz dentro del botón objetivo | Color confirmado: rojo |
| Resistencia del LED | 1 | Limita la corriente del LED | **150 Ω** (≈ 8,7 mA) |
| Capacitor electrolítico 470–1000 µF, ≥ 10 V | 1 | Absorbe los picos de corriente de los servos | **Respetar la polaridad** |
| Capacitor cerámico 100 nF | 1 | Filtra ruido de alta frecuencia en el riel de 5 V | Junto al electrolítico |
| Cable flexible de 2 hilos (×2) | — | LDR por el brazo; LED hasta el botón | Con holgura en el codo |

---

# 3. ALIMENTACIÓN

## 3.1 Arquitectura
* **ESP32:** por **USB desde el PC**. Es necesario de todos modos para registrar los episodios por el puerto serial.
* **Servos:** por la **fuente externa de 5 V / 2 A**, nunca desde el pin 5 V o 3V3 del ESP32. Cuando un servo arranca o se frena contra la carga, la corriente sube bruscamente. Si comparte alimentación con el ESP32, el voltaje cae y la placa se reinicia (*brownout*).
* **Tierra común:** el GND de la fuente y el GND del ESP32 **deben unirse**. Sin una referencia común, el pulso PWM no tiene significado para el servo.
* **No conectar** la fuente externa al pin 5 V/VIN del ESP32 mientras esté conectado el USB: dos fuentes en paralelo pueden enviar corriente de una a otra.

## 3.2 Presupuesto de corriente
La hoja de datos del SG90 no especifica la corriente. Los valores siguientes son el **orden de magnitud reportado** en mediciones de usuarios y se deben **medir** con el robot:

| Condición por servo | Corriente aproximada |
| :--- | :--- |
| En reposo | decenas de mA |
| Moviéndose con poca carga | 100–250 mA |
| Bloqueado (*stall*) | 650–750 mA |

Con los dos servos bloqueados a la vez se llega a unos 1,5 A, por debajo de los 2 A de la fuente. En el entrenamiento se mueve **un servo por paso**, así que el consumo típico es mucho menor.

## 3.3 Desacoplo
El capacitor de **470–1000 µF**, entre 5 V y GND **lo más cerca posible de los conectores de los servos**, entrega la corriente de los picos mientras la fuente y los cables responden. El cerámico de 100 nF en paralelo filtra el ruido rápido que generan los motores.

---

# 4. SERVOMOTORES SG90

## 4.1 Señal de control
El SG90 recibe un pulso cada **20 ms (50 Hz)**. El **ancho del pulso** define el ángulo:

$$\text{pulso}(\theta) = P_{\min} + \frac{\theta}{180°}\,(P_{\max} - P_{\min})$$

Valores provisionales: $P_{\min} = 500\ \mu s$ (0°) y $P_{\max} = 2400\ \mu s$ (180°). Cada unidad es distinta, así que se miden en la calibración (PROT-01). El firmware genera el PWM con la librería `ESP32Servo`, que usa el periférico LEDC del ESP32.

## 4.2 Del ángulo del modelo al ángulo del servo
El modelo usa $q_1$ (desde el eje x) y $q_2$ (**relativo al eslabón 1**). El servo puede estar montado con un desfase o girar al revés. Por eso el firmware aplica:

$$\theta_{\text{hombro}} = q_1 + \text{offset}_1, \qquad \theta_{\text{codo}} = \begin{cases} q_2 + \text{offset}_2 & \text{sentido normal} \\ 180° - (q_2 + \text{offset}_2) & \text{si está invertido} \end{cases}$$

Los offsets y la inversión (`offset_hombro_deg`, `offset_codo_deg`, `invertir_codo`) se determinan en la calibración. El firmware **satura** los ángulos al rango articular, así que nunca ordena un ángulo fuera de 0–180° (hombro) ni de 0–150° (codo).

## 4.3 Nivel lógico
El ESP32 entrega pulsos de **3,3 V** y los servos se alimentan con 5 V. En la práctica la mayoría de los SG90 reconocen 3,3 V como nivel alto. Si un servo tiembla o no responde, se agrega un conversor de nivel o un transistor.

---

# 5. SENSOR ÓPTICO: LDR EN LA PUNTA Y LED EN EL BOTÓN

## 5.1 Principio
La LDR (fotorresistencia) **baja su resistencia cuando recibe más luz**. Según la hoja de datos típica del GL5528: unos **10–20 kΩ a 10 lux** y **≥ 1 MΩ en oscuridad** (verificar con la hoja del lote). Cuando la punta está sobre el botón, el LED ilumina la LDR desde abajo y su resistencia cae.

## 5.2 Divisor de voltaje
El ADC del ESP32 mide voltaje, no resistencia. Se arma un divisor con la **LDR arriba (a 3,3 V)** y una **resistencia fija Rf abajo (a GND)**. El punto medio va a GPIO 34:

$$V_{\text{ADC}} = 3{,}3\ \text{V} \cdot \frac{R_f}{R_f + R_{\text{LDR}}}$$

Con esta disposición, **más luz da más voltaje y una lectura más alta**. Resultado de `calculos_electronica.py` (cuentas ideales de un ADC de 12 bits, 0–4095):

| $R_{\text{LDR}}$ | Iluminación (orientativa) | Rf = 4,7 kΩ | Rf = 10 kΩ |
| ---: | :--- | :---: | :---: |
| 500 Ω | LED muy cerca | 2,98 V · 3701 | 3,14 V · 3900 |
| 1 kΩ | LED a pocos mm | 2,72 V · 3377 | 3,00 V · 3723 |
| 3 kΩ | luz intensa | 2,01 V · 2500 | 2,54 V · 3150 |
| 10 kΩ | luz moderada | 1,06 V · 1309 | 1,65 V · 2048 |
| 50 kΩ | penumbra | 0,28 V · 352 | 0,55 V · 683 |
| 1 MΩ | oscuridad | 0,02 V · 19 | 0,03 V · 41 |

**Elección de Rf:** el divisor es más sensible cuando Rf es parecida a la resistencia de la LDR en la zona de trabajo. Si con el LED la LDR baja a ~1 kΩ y con la luz ambiente queda en ~3 kΩ, la diferencia de lectura es de **877 cuentas con 4,7 kΩ** y de **573 con 10 kΩ**. Se recomienda **4,7 kΩ**; se confirma midiendo en la calibración (PROT-03).

> ⚠️ El ADC del ESP32 es **no lineal cerca de 0 V y por encima de ~3,1 V**. Conviene trabajar en la zona media. Se usa **GPIO 34 (ADC1)** porque el ADC2 no funciona cuando el WiFi está activo.

## 5.3 Resistencia del LED del botón
Desde un GPIO de 3,3 V, con una corriente de unos 8 mA (el ESP32 admite del orden de 20 mA por pin):

$$R = \frac{3{,}3\ \text{V} - V_f}{I}$$

| Color del LED | $V_f$ típica | R calculada | Valor comercial |
| :--- | :---: | :---: | :---: |
| Rojo | 2,0 V | 162 Ω | **150 Ω** |
| Amarillo | 2,1 V | 150 Ω | 150 Ω |
| Verde | 2,2 V | 137 Ω | 150 Ω |
| Azul o blanco | 3,0 V | 37 Ω | ⚠️ margen insuficiente |

**El LED del proyecto es rojo (confirmado):** se conecta GPIO 25 → **150 Ω** → ánodo del LED (pata larga) → cátodo (pata corta, lado plano) → GND. La corriente es $(3{,}3 - 2{,}0)/150 \approx 8{,}7$ mA, dentro de lo que admite un pin del ESP32. La caída real del LED se comprueba con el multímetro.

Si en algún momento se cambiara a un LED azul o blanco, 3,3 V apenas superan su caída directa: habría que encenderlo desde 5 V con un transistor NPN (GPIO 25 → 1 kΩ → base; LED + 120 Ω entre 5 V y el colector; emisor a GND).

## 5.4 Medición diferencial
La LDR va en la punta y **se mueve**, así que la luz ambiente que recibe cambia con la pose del brazo. Un umbral fijo sobre una sola lectura daría falsos positivos. El firmware mide dos veces:
1. LED **apagado** → lectura de la luz ambiente.
2. LED **encendido** → lectura de ambiente + LED.
3. **Δ = encendido − apagado** es la contribución del LED. Llegó si $\Delta \geq$ umbral.

El umbral (400 cuentas, provisional) se fija con la curva de falsos y verdaderos positivos medida en la calibración. Entre lecturas se esperan 15 ms, porque la LDR tarda decenas de milisegundos en responder.

---

# 6. TABLA DE CONEXIONES

| ESP32 | Conecta a | Notas |
| :--- | :--- | :--- |
| **GPIO 18** | Señal del servo del **hombro** (cable naranja) | PWM 50 Hz |
| **GPIO 19** | Señal del servo del **codo** (cable naranja) | PWM 50 Hz |
| **GPIO 34** | Punto medio del divisor LDR–Rf | ADC1, solo entrada |
| **3V3** | Extremo superior de la LDR | Alimenta solo el divisor |
| **GPIO 25** | Resistencia de 150 Ω → ánodo del LED rojo del botón | Salida digital |
| **GND** | Rf, cátodo del LED, **GND de la fuente externa** | **Tierra común obligatoria** |

| Fuente 5 V / 2 A | Conecta a |
| :--- | :--- |
| **+5 V** | Rojo de ambos servos, + del capacitor electrolítico |
| **GND** | Café/negro de ambos servos, − del capacitor, **GND del ESP32** |

Ninguno de estos pines afecta el arranque del ESP32: GPIO 18, 19, 25 y 34 no son pines de *strapping*.

```mermaid
flowchart TB
  subgraph Fuente["Fuente 5 V / 2 A"]
    V5["+5 V"]; G5["GND"]
  end
  subgraph ESP32["ESP32 DevKit (USB al PC)"]
    P18["GPIO 18"]; P19["GPIO 19"]; P34["GPIO 34"]; P25["GPIO 25"]; P33["3V3"]; PG["GND"]
  end
  C["C 470–1000 µF + 100 nF"]
  SH["Servo hombro<br/>rojo · café · naranja"]; SC["Servo codo<br/>rojo · café · naranja"]
  LDR["LDR (punta)"]; RF["Rf 4,7 kΩ"]; RL["R LED 150 Ω"]; LED["LED (botón)"]
  V5 --> SH & SC & C
  G5 --> SH & SC & C
  G5 --- PG
  P18 --> SH
  P19 --> SC
  P33 --> LDR --> P34
  P34 --> RF --> PG
  P25 --> RL --> LED --> PG
  %% LED rojo, R = 150 Ω
```

---

# 7. CABLEADO POR EL BRAZO Y EL BOTÓN

* **LDR:** dos hilos delgados y flexibles desde la punta, a lo largo del eslabón 2. En el codo deben tener una **curva de holgura** que permita el giro completo de 0° a 150° sin tensar el cable ni frenar el servo. Se fija con cinta o bridas al eslabón, sin cruzar el eje.
* **Capuchón:** un tubo corto opaco alrededor de la LDR, abierto solo hacia el tablero, reduce la luz lateral y mejora el contraste con el LED.
* **Botón:** dos hilos desde el ESP32 hasta el LED. Como el botón se reposiciona entre P1–P4, el cable debe alcanzar los cuatro agujeros sin cruzar la zona de barrido del brazo.
* **Servos:** el cable del servo del codo viaja con el eslabón 1. Hay que verificar que no roce la base en todo el rango del hombro.

---

# 8. VERIFICACIÓN ANTES DE ENERGIZAR
- [ ] GND de la fuente unido al GND del ESP32.
- [ ] Rojo de los servos a +5 V de la fuente, **no** al ESP32.
- [ ] Capacitor electrolítico con la polaridad correcta (franja = negativo a GND).
- [ ] LDR al pin **3V3** (no a 5 V: el ADC admite como máximo 3,3 V).
- [ ] Resistencia en serie con el LED.
- [ ] Brazo en una posición segura antes del primer encendido; el firmware lleva los servos a (90°, 150°) al arrancar.
- [ ] Con el multímetro: 5 V en el riel de los servos y 0 V entre los dos GND.

---

# 9. PRIMERAS PRUEBAS CON EL FIRMWARE
Con el monitor serial a 115200 baudios (`06_firmware/README.md`):

| Comando | Qué comprobar |
| :--- | :--- |
| `estado` | Responde con la versión y la memoria libre: el ESP32 funciona |
| `ir 90 90` | Ambos servos se mueven y el codo queda a 90° respecto al eslabón 1 |
| `ir 0 0` y `ir 180 0` | El hombro llega a sus extremos sin chocar |
| `ldr 20` | Con la punta lejos del botón, Δ es pequeño |
| `ir` a un objetivo y `ldr 20` | Con la punta sobre el botón, Δ es claramente mayor |

---

# 10. MEDICIONES PENDIENTES (CALIBRACIÓN, G1)
| Parámetro | Cómo se mide | Dónde se registra |
| :--- | :--- | :--- |
| Pulsos de 0° y 180° de cada servo | `ir` + transportador o foto con escala | `servo_pulso_min_us`, `servo_pulso_max_us` |
| Offset y sentido del codo | Comparar el ángulo ordenado con el medido | `offset_codo_deg`, `invertir_codo` |
| Tiempo de asentamiento | Video a cámara lenta de un paso de 5° | `tiempo_asentamiento_ms` |
| Umbral de la LDR | `ldr 50` sobre cada objetivo y lejos de ellos, con y sin luz del cuarto | `ldr_umbral_delta` |
| Corriente real de los servos | Multímetro en serie con la fuente | Este documento, sección 3.2 |

Cada valor medido se cambia en `config/robot_params.json` y se regenera `config.h` con `python3 04_modelado/scripts/generar_config_h.py`.

---

## Referencias
* Hojas de datos: TowerPro SG90 (servo), GL5528 (fotorresistencia), Espressif ESP32 / ESP32-WROOM-32 (pines, ADC, LEDC).
* Librería `ESP32Servo` (Kevin Harrington, John K. Bennett).
* Enunciado del proyecto *Brazo Robótico Planar de 2 DOF* (tabla de hardware y restricciones).
