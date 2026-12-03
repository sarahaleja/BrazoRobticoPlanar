# Firmware del ESP32: agente Q-Learning embebido

**Proyecto:** Brazo robótico planar de 2 GDL · Diseño de Agentes Inteligentes 2026-2 · Universidad del Cauca

> Esta guía se genera con `python3 06_firmware/construir_guia.py`: los fragmentos de código se copian del firmware, así que siempre coinciden con él. **No editar a mano.**

---

## Objetivos
* Llevar al **ESP32** el mismo agente de **Q-Learning tabular** validado en la simulación (`05_simulacion/`).
* Entender cada parte del código: **configuración, entorno, agente, hardware, almacenamiento y programa principal**.
* **Compilar, cargar, calibrar y entrenar** el robot, y registrar los datos de cada episodio.

## Descripción
El firmware convierte al ESP32 en el agente. En cada movimiento elige una acción con la política ε-greedy, mueve un servo 5°, mide con la **LDR de la punta** si llegó al **LED del botón**, calcula la recompensa y actualiza su **tabla Q**. Las tablas se guardan en la memoria flash, así el aprendizaje no se pierde al apagar.

> 📌 **Estado:** el firmware **compila para el ESP32** (GitHub Actions) y la lógica del agente (`entorno.cpp`, `agente.cpp`) **coincide con la simulación de Python** (prueba de paridad, sección 11). **Todavía no se ha probado en la placa**: compilar no es lo mismo que funcionar. Los parámetros de hardware son provisionales hasta la calibración.

---

# 1. ARQUITECTURA

La carpeta `BrazoQLearning/` es a la vez el *sketch* de Arduino IDE y el código fuente de PlatformIO (compilación verificada solo con PlatformIO).

| Archivo | Responsabilidad | ¿Depende de Arduino? |
| :--- | :--- | :---: |
| `config.h` | Todos los parámetros, **generados** desde `config/robot_params.json` | No |
| `entorno.h / .cpp` | El MDP: estado, cinemática directa, transición, recompensa, fin del episodio | No |
| `agente.h / .cpp` | Tabla Q, política ε-greedy, regla de Q-Learning, generador aleatorio | No |
| `robot.h / .cpp` | Servos SG90 (PWM) y sensor óptico (LDR + LED) | Sí |
| `almacenamiento.h / .cpp` | Guardar y cargar las tablas Q en flash (LittleFS) | Sí |
| `BrazoQLearning.ino` | Programa principal: comandos por serial, episodios, registro de datos | Sí |

`entorno` y `agente` están escritos en **C++ puro**, sin Arduino. Así se compilan también en el PC para compararlos con Python.

Flujo de **un movimiento** durante el entrenamiento:

```mermaid
flowchart LR
  A["Estado s<br/>(q1, q2)"] --> B["Agente: acción a<br/>ε-greedy"]
  B --> C["Entorno: s' = siguiente(a)<br/>¿fuera de rango?"]
  C -->|no| D["Robot: mover servo<br/>y esperar"]
  C -->|sí| E
  D --> E["Robot: medir LDR<br/>LED apagado / encendido"]
  E --> F["Entorno: completar()<br/>recompensa y fin"]
  F --> G["Agente: actualizar Q(s, a)"]
  G -->|¿llegó o 150 movimientos?| A
```

---

# 2. CONFIGURACIÓN: `config.h`

Ningún número está escrito a mano en el firmware. `04_modelado/scripts/generar_config_h.py` lee `config/robot_params.json`, la misma fuente que usa la simulación, y escribe `config.h`. La prueba `test_config_h_sincronizado` falla si alguien cambia el JSON y olvida regenerarlo.

*`BrazoQLearning/config.h` (generado)*
```cpp
// ---- MDP y recompensas -----------------------------------------------
constexpr float GAMMA = 0.95f;
constexpr float ALPHA = 0.3f;
constexpr int MAX_PASOS = 150;
constexpr float TOLERANCIA_MM = 5.0f;
constexpr float R_PASO = -1.0f;
constexpr float R_META = 100.0f;
constexpr float R_LIMITE = -5.0f;
constexpr float ESCALA_PHI_MM = 10.0f;
constexpr bool USAR_APROXIMACION = true;
```

El archivo también trae una **huella** (`CONFIG_HUELLA`), un resumen del JSON con el que se generó. Se guarda junto con cada tabla Q: si la configuración cambia, una tabla vieja no se carga por error.

Después de calibrar, el procedimiento es:
1. Editar el valor en `config/robot_params.json` (por ejemplo, `tiempo_asentamiento_ms`).
2. Ejecutar `python3 04_modelado/scripts/generar_config_h.py`.
3. Volver a compilar y cargar.

---

# 3. EL ENTORNO EN C++

## 3.1 Estado y resultado de un movimiento
El estado son los índices $(i_1, i_2)$ de los ángulos ($q = 5° \cdot i$). La fila de la tabla Q es $s = 31\,i_1 + i_2$, la misma fórmula que en Python.

*`BrazoQLearning/entorno.h`*
```cpp
// Estado: índices de los ángulos. q1 = Q1_MIN + i1*DQ_DEG, q2 = Q2_MIN + i2*DQ_DEG
struct Estado {
  int i1;
  int i2;
};

// Resultado de un movimiento, con la recompensa desglosada (igual que Paso en Python)
struct ResultadoPaso {
  Estado s;              // nueva pose
  float recompensa;      // recompensa total
  bool terminado;        // llegó al objetivo (estado terminal)
  bool truncado;         // se agotaron los movimientos (no es terminal)
  bool fuera;            // la acción habría salido del rango del servo
  float distancia_mm;    // distancia estimada (cinemática directa) al objetivo
  float r_paso, r_limite, r_meta, r_aprox;
};
```

## 3.2 Cinemática directa y potencial de acercamiento
Solo se usa para **estimar** la posición de la punta y calcular el término de acercamiento $F = \gamma\Phi(s') - \Phi(s)$, con $\Phi = -d/10\ \text{mm}$. No hay cinemática inversa.

*`BrazoQLearning/entorno.cpp`*
```cpp
// Cinemática directa: posición estimada de la punta [mm] a partir de los ángulos.
// x = L1 cos q1 + L2 cos(q1+q2),  y = L1 sin q1 + L2 sin(q1+q2)   (q2 relativo al eslabón 1)
void Entorno::cinematicaDirecta(const Estado& s, float& x, float& y) {
  const float GRAD = 3.14159265358979f / 180.0f;
  const float a = q1(s) * GRAD;
  const float b = (q1(s) + q2(s)) * GRAD;
  x = L1_MM * cosf(a) + L2_MM * cosf(b);
  y = L1_MM * sinf(a) + L2_MM * sinf(b);
}

float Entorno::distancia(const Estado& s) const {
  float x, y;
  cinematicaDirecta(s, x, y);
  return hypotf(x - OBJETIVO_X[obj_], y - OBJETIVO_Y[obj_]);
}

// Potencial de acercamiento Phi(s) = -d(s)/escala; vale 0 en el estado terminal
float Entorno::potencial(const Estado& s, bool terminal) const {
  return terminal ? 0.0f : -distancia(s) / ESCALA_PHI_MM;
}
```

## 3.3 Dinámica en dos pasos
En la simulación, `step()` hace todo de una vez. En el robot, entre calcular la nueva pose y saber si llegó, hay que **mover el servo y leer la LDR**. Por eso la dinámica se divide en dos:
* `siguiente(a)`: qué pose resulta de la acción. Si saldría del rango, el brazo no se mueve.
* `completar(...)`: con la pose alcanzada y la lectura del sensor, calcula la recompensa ($-1$ por movimiento, $-5$ por el tope, $+100$ al llegar, más el acercamiento) y decide si el episodio terminó.

*`BrazoQLearning/entorno.cpp`*
```cpp
// 1) Transición: mueve una articulación ±5°. Si saldría del rango del servo, el brazo no se mueve.
Estado Entorno::siguiente(int accion, bool& fuera) const {
  Estado n = s_;
  const int d = ACCION_DELTA[accion] / DQ_DEG;          // +1 o -1 índice
  if (ACCION_EJE[accion] == 0) n.i1 += d; else n.i2 += d;
  fuera = (n.i1 < 0 || n.i1 >= N1 || n.i2 < 0 || n.i2 >= N2);
  return fuera ? s_ : n;
}

// 2) Recompensa y fin del episodio, una vez que el brazo está en s_sig.
//    modo_exito: 0 = cinemática directa (simulación), 1 = LDR (robot), 2 = LDR y cinemática directa
ResultadoPaso Entorno::completar(const Estado& s_sig, bool fuera, bool ldr_detecta, int modo_exito) {
  ResultadoPaso r{};
  const bool por_fk = distancia(s_sig) <= TOLERANCIA_MM;
  bool llego = false;
  if (modo_exito == 0) llego = por_fk;
  else if (modo_exito == 1) llego = ldr_detecta;
  else llego = ldr_detecta && por_fk;

  t_ += 1;
  r.s = s_sig;
  r.fuera = fuera;
  r.terminado = llego;
  r.r_paso = R_PASO;                                   // -1 por movimiento
  r.r_limite = fuera ? R_LIMITE : 0.0f;                // -5 si intentó pasar el tope
  r.r_meta = llego ? R_META : 0.0f;                    // +100 al llegar
  r.r_aprox = USAR_APROXIMACION ? GAMMA * potencial(s_sig, llego) - potencial(s_, false) : 0.0f;
  r.recompensa = r.r_paso + r.r_limite + r.r_meta + r.r_aprox;
  r.truncado = !llego && t_ >= MAX_PASOS;              // agotó los movimientos (no es terminal)
  r.distancia_mm = distancia(s_sig);
  s_ = s_sig;
  return r;
}
```

`modo_exito` define qué significa «llegó»: **0** por cinemática directa (simulación y prueba de paridad), **1** por la LDR (robot, decisión D-12) o **2** si coinciden ambos.

---

# 4. EL AGENTE Q-LEARNING

## 4.1 La tabla Q en memoria
*`BrazoQLearning/agente.h`*
```cpp
// Una tabla Q por objetivo: 4 objetivos x 1147 estados x 4 acciones, en float (4 bytes).
// Memoria: 4 * 1147 * 4 * 4 = 73 408 bytes, en la RAM del ESP32 (~320 KB disponibles).
class AgenteQ {
 public:
  float Q[N_OBJETIVOS][N_ESTADOS][N_ACCIONES];
  uint32_t episodios[N_OBJETIVOS];     // episodios entrenados por objetivo (para el decaimiento de ε)
```

Las cuatro tablas ocupan **73 408 bytes (71,7 KiB)** en la RAM. El ESP32 tiene unos 320 KiB de RAM de datos, así que caben con margen. Se declaran como objeto **global** porque en la pila de una función no caben.

## 4.2 Exploración y explotación (ε-greedy)
$\varepsilon_k = \max(0{,}05,\ 0{,}98^k)$, donde $k$ es el número de episodios ya entrenados **de ese objetivo**. Si hay empate entre las mejores acciones, se elige una al azar, igual que en Python.

*`BrazoQLearning/agente.cpp`*
```cpp
// Decaimiento exponencial por episodio: eps_k = max(EPS_MIN, EPS0 * EPS_DECAIMIENTO^k)
float AgenteQ::epsilon(int objetivo) const {
  const float e = EPS0 * powf(EPS_DECAIMIENTO, static_cast<float>(episodios[objetivo]));
  return e > EPS_MIN ? e : EPS_MIN;
}

// Explotar: la acción con mayor Q; si hay empate, una de las empatadas al azar
int AgenteQ::accionGreedy(int objetivo, int s) {
  const float* fila = Q[objetivo][s];
  float mejor = fila[0];
  for (int a = 1; a < N_ACCIONES; ++a) if (fila[a] > mejor) mejor = fila[a];
  int empatadas[N_ACCIONES];
  int n = 0;
  for (int a = 0; a < N_ACCIONES; ++a) if (fila[a] == mejor) empatadas[n++] = a;
  return empatadas[rng_.entero(n)];
}

// Política epsilon-greedy: con probabilidad eps explora al azar; si no, explota
int AgenteQ::elegirAccion(int objetivo, int s, float eps) {
  if (rng_.uniforme() < eps) return rng_.entero(N_ACCIONES);   // explorar
  return accionGreedy(objetivo, s);                            // explotar
}
```

## 4.3 Regla de actualización
$$Q(s,a) \leftarrow Q(s,a) + \alpha\,\big[r + \gamma \max_{a'} Q(s',a') - Q(s,a)\big]$$

*`BrazoQLearning/agente.cpp`*
```cpp
// Regla de Q-Learning:  Q(s,a) <- Q(s,a) + alpha * [ r + gamma * max_a' Q(s',a') - Q(s,a) ]
// Si s' es terminal no hay futuro: el objetivo TD es solo r. En un truncamiento sí se usa Q(s').
float AgenteQ::actualizar(int objetivo, int s, int a, float r, int s_sig, bool terminal) {
  float max_sig = Q[objetivo][s_sig][0];
  for (int b = 1; b < N_ACCIONES; ++b) if (Q[objetivo][s_sig][b] > max_sig) max_sig = Q[objetivo][s_sig][b];
  const float objetivo_td = terminal ? r : r + GAMMA * max_sig;
  const float error_td = objetivo_td - Q[objetivo][s][a];
  Q[objetivo][s][a] += ALPHA * error_td;
  return error_td;
}
```

Un **truncamiento** (150 movimientos sin llegar) **no** es terminal: se sigue usando $Q(s')$, porque el brazo no llegó a una situación sin futuro.

---

# 5. HARDWARE: SERVOS Y SENSOR ÓPTICO

## 5.1 Servos
El ángulo del modelo se convierte en el ángulo del servo (offset y sentido, por calibrar) y luego en un ancho de pulso. Los ángulos se **saturan** por software, así que nunca se ordena uno fuera del rango.

*`BrazoQLearning/robot.cpp`*
```cpp
// Ángulo articular del modelo -> ángulo que se ordena al servo (offset y sentido, por calibrar)
int Robot::anguloServoHombro(int q1) const {
  return constrain(q1 + OFFSET_HOMBRO_DEG, 0, 180);
}
int Robot::anguloServoCodo(int q2) const {
  int a = q2 + OFFSET_CODO_DEG;
  if (INVERTIR_CODO) a = 180 - a;
  return constrain(a, 0, 180);
}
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
void Robot::moverA(int q1, int q2) {
  escribir(q1, q2);
  delay(TIEMPO_ASENTAMIENTO_MS);                  // esperar a que el servo llegue y se estabilice
}
void Robot::moverSuave(int q1, int q2) {
  // Grado a grado, para no golpear la estructura al volver a la pose inicial
  while (q1_ != q1 || q2_ != q2) {
    int n1 = q1_ + (q1 > q1_) - (q1 < q1_);
    int n2 = q2_ + (q2 > q2_) - (q2 < q2_);
    escribir(n1, n2);
    delay(15);
  }
  delay(TIEMPO_ASENTAMIENTO_MS);
}
void Robot::soltar() {
  hombro_.detach();
  codo_.detach();
}
```

## 5.2 LDR y LED: medición diferencial
La LDR va en la punta y se mueve, así que la luz ambiente que recibe cambia con la pose. El firmware mide con el LED del botón **apagado** y **encendido**, y usa la diferencia. Detalles del circuito en `03_electronica/README.md`.

*`BrazoQLearning/robot.cpp`*
```cpp
int Robot::leerLDR() {
  long suma = 0;
  for (int i = 0; i < LDR_MUESTRAS; ++i) suma += analogRead(PIN_LDR);
  return static_cast<int>(suma / LDR_MUESTRAS);
}

// Medición diferencial: la luz ambiente se resta comparando LED apagado y encendido.
// Con la LDR arriba (hacia 3,3 V) y la resistencia fija abajo, más luz -> mayor voltaje -> mayor lectura.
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

// ¿La punta está sobre el botón? Sí, si el LED aumenta la lectura más que el umbral calibrado
bool Robot::detectaObjetivo(LecturaLDR* lectura) {
  LecturaLDR l = medirDiferencial();
  if (lectura) *lectura = l;
  return l.delta >= LDR_UMBRAL_DELTA;
}
```

---

# 6. ALMACENAMIENTO EN FLASH

La partición NVS por defecto (unos 20 KiB) es más pequeña que las tablas (71,7 KiB). Por eso se usa **LittleFS**, un sistema de archivos en la flash, con un archivo por objetivo (`/q_P1.bin`, …).

*`BrazoQLearning/almacenamiento.cpp`*
```cpp
// Cabecera: si cambia la configuración (estados, acciones, recompensas), la tabla guardada ya no es válida
struct Cabecera {
  uint32_t magia;          // identifica el formato
  char huella[16];         // CONFIG_HUELLA de config.h al guardar
  uint32_t episodios;      // episodios entrenados de este objetivo
};
static const uint32_t MAGIA = 0x51544231;   // "QTB1"

static String ruta(int objetivo) { return String("/q_") + OBJETIVO_NOMBRE[objetivo] + ".bin"; }

bool iniciarAlmacenamiento() { return LittleFS.begin(true); }   // true: formatea si no existe

bool guardarTabla(const AgenteQ& agente, int objetivo) {
  File f = LittleFS.open(ruta(objetivo), "w");
  if (!f) return false;
  Cabecera c{MAGIA, {0}, agente.episodios[objetivo]};
  strncpy(c.huella, CONFIG_HUELLA, sizeof(c.huella) - 1);
  bool ok = f.write(reinterpret_cast<const uint8_t*>(&c), sizeof(c)) == sizeof(c) &&
            f.write(reinterpret_cast<const uint8_t*>(agente.Q[objetivo]), BYTES_TABLA) == BYTES_TABLA;
  f.close();
  return ok;
}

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

Para no desgastar la flash, la tabla se guarda **cada 10 episodios** y al terminar el comando `entrenar`, **nunca en cada movimiento**.

---

# 7. PROGRAMA PRINCIPAL

## 7.1 Objetos globales
*`BrazoQLearning/BrazoQLearning.ino`*
```cpp
// Objetos globales. La tabla Q (73 KB) va en memoria estática, no en la pila.
Robot robot;
Entorno entorno;
AgenteQ agente(1);
int objetivo = 1;          // índice del objetivo activo (0 = P1 ... 3 = P4); por defecto P2
bool detener = false;      // se activa con el comando "parar" durante el entrenamiento
```

## 7.2 Un episodio de entrenamiento en el robot
Es el mismo bucle de la simulación: elegir acción → mover → medir → recompensa → actualizar. Al final se imprime **una línea CSV por episodio**.

*`BrazoQLearning/BrazoQLearning.ino`*
```cpp
// ---------------------------------------------------------------------
// Un episodio de entrenamiento en el robot real
//   reset -> repetir { elegir acción ε-greedy -> mover servo -> medir LDR -> recompensa -> actualizar Q }
// ---------------------------------------------------------------------
static void episodioEntrenamiento() {
  const float eps = agente.epsilon(objetivo);
  entorno.reset(objetivo);
  robot.moverSuave(Entorno::q1(entorno.estado()), Entorno::q2(entorno.estado()));   // volver al inicio

  const unsigned long t0 = millis();
  float G = 0.0f;
  int choques = 0;
  ResultadoPaso r{};
  LecturaLDR lectura{0, 0, 0};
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
  agente.episodios[objetivo] += 1;

  // Registro: una línea CSV por episodio (la recoge 07_validacion/registrar_serial.py)
  // EP,objetivo,episodio,pasos,recompensa,exito,epsilon,dist_fk_mm,ldr_delta,duracion_ms,choques
  Serial.printf("EP,%s,%lu,%d,%.3f,%d,%.4f,%.2f,%d,%lu,%d\n", OBJETIVO_NOMBRE[objetivo],
                (unsigned long)agente.episodios[objetivo], entorno.pasos(), G, r.terminado ? 1 : 0, eps,
                r.distancia_mm, lectura.delta, millis() - t0, choques);
}
```

## 7.3 Evaluación sin exploración
*`BrazoQLearning/BrazoQLearning.ino`*
```cpp
// Recorrido sin exploración (ε = 0) que muestra la trayectoria aprendida
static void evaluar() {
  entorno.reset(objetivo);
  robot.moverSuave(Entorno::q1(entorno.estado()), Entorno::q2(entorno.estado()));
  Serial.printf("TR,%d,%d\n", Entorno::q1(entorno.estado()), Entorno::q2(entorno.estado()));
  ResultadoPaso r{};
  LecturaLDR lectura{0, 0, 0};
  do {
    const int a = agente.accionGreedy(objetivo, Entorno::indicePlano(entorno.estado()));
    bool fuera = false;
    const Estado s_sig = entorno.siguiente(a, fuera);
    if (!fuera) robot.moverA(Entorno::q1(s_sig), Entorno::q2(s_sig));
    r = entorno.completar(s_sig, fuera, robot.detectaObjetivo(&lectura), MODO_EXITO);
    Serial.printf("TR,%d,%d\n", Entorno::q1(r.s), Entorno::q2(r.s));
    revisarParada();
  } while (!r.terminado && !r.truncado && !detener);
  Serial.printf("EV,%s,%d,%d,%.2f,%d\n", OBJETIVO_NOMBRE[objetivo], entorno.pasos(), r.terminado ? 1 : 0,
                r.distancia_mm, lectura.delta);
}
```

## 7.4 Comandos por el monitor serial (115200 baudios, terminar con Enter)
*`BrazoQLearning/BrazoQLearning.ino`*
```cpp
static void ejecutar(String linea) {
  linea.trim();
  if (linea.isEmpty()) return;
  const int sp = linea.indexOf(' ');
  const String cmd = sp < 0 ? linea : linea.substring(0, sp);
  const String arg = sp < 0 ? "" : linea.substring(sp + 1);
  detener = false;

  if (cmd == "objetivo") {
    const int k = buscarObjetivo(arg);
    if (k < 0) Serial.println("# objetivo desconocido");
    else { objetivo = k; Serial.printf("# objetivo %s (%.0f, %.0f) mm\n", OBJETIVO_NOMBRE[k], OBJETIVO_X[k], OBJETIVO_Y[k]); }
  } else if (cmd == "entrenar") {
    const int n = max(1, (int)arg.toInt());
    for (int i = 0; i < n && !detener; ++i) {
      episodioEntrenamiento();
      if (agente.episodios[objetivo] % GUARDAR_CADA_EPISODIOS == 0) guardarTabla(agente, objetivo);
    }
    guardarTabla(agente, objetivo);                 // guardar al terminar (no en cada paso: cuida la flash)
    robot.moverSuave(Q1_INICIAL, Q2_INICIAL);
  } else if (cmd == "evaluar") {
    evaluar();
  } else if (cmd == "ir") {
    const int sp2 = arg.indexOf(' ');
    robot.moverSuave(arg.substring(0, sp2).toInt(), arg.substring(sp2 + 1).toInt());
    Serial.printf("# q=(%d,%d)\n", robot.q1(), robot.q2());
  } else if (cmd == "inicio") {
    robot.moverSuave(Q1_INICIAL, Q2_INICIAL);
  } else if (cmd == "ldr") {
    const int n = arg.isEmpty() ? 1 : max(1, (int)arg.toInt());
    for (int i = 0; i < n; ++i) {
      const LecturaLDR l = robot.medirDiferencial();
      Serial.printf("LDR,%d,%d,%d,%d,%d\n", l.apagado, l.encendido, l.delta, robot.q1(), robot.q2());
    }
  } else if (cmd == "guardar") {
    Serial.println(guardarTabla(agente, objetivo) ? "# tabla guardada" : "# error al guardar");
  } else if (cmd == "cargar") {
    Serial.println(cargarTabla(agente, objetivo) ? "# tabla cargada" : "# no habia tabla valida (queda en cero)");
  } else if (cmd == "borrar") {
    agente.borrar(objetivo);
    borrarTablaGuardada(objetivo);
    Serial.println("# tabla reiniciada");
  } else if (cmd == "semilla") {
    agente.sembrar((uint32_t)arg.toInt());
    Serial.printf("# semilla %lu\n", (unsigned long)arg.toInt());
  } else if (cmd == "soltar") {
    robot.soltar();
  } else if (cmd == "estado") {
    estado();
  } else {
    ayuda();
  }
  fin();
}
```

| Comando | Qué hace |
| :--- | :--- |
| `objetivo P1` … `P4` | Elige el objetivo activo (cada uno tiene su propia tabla Q) |
| `entrenar 100` | Entrena 100 episodios; escribir `parar` los interrumpe entre movimientos |
| `evaluar` | Recorre la política aprendida sin explorar e imprime la trayectoria |
| `ir 105 60` | Mueve el brazo a esos ángulos (para calibrar) |
| `inicio` | Vuelve a la pose inicial (90°, 150°) |
| `ldr 20` | 20 mediciones diferenciales de la LDR (para calibrar el umbral) |
| `guardar` / `cargar` / `borrar` | Tabla Q del objetivo activo en flash |
| `semilla 123` | Fija la semilla del generador aleatorio (reproducibilidad) |
| `estado` / `soltar` / `ayuda` | Información, servos sin fuerza, lista de comandos |

## 7.5 Formato de los datos
| Prefijo | Campos | Uso |
| :--- | :--- | :--- |
| `EP` | objetivo, episodio, movimientos, recompensa acumulada, éxito, ε, distancia FK [mm], Δ LDR, duración [ms], choques con el tope | Curvas de aprendizaje **experimentales** |
| `EV` | objetivo, movimientos, éxito, distancia FK [mm], Δ LDR | Resultado de `evaluar` |
| `TR` | q1, q2 | Trayectoria de `evaluar` (para dibujarla) |
| `LDR` | lectura apagado, encendido, Δ, q1, q2 | Calibración del sensor |
| `#` | texto | Mensajes; no son datos |
| `FIN` | — | Fin de cada comando |

---

# 8. COMPILAR Y CARGAR

El enunciado exige código C/C++ para **Arduino IDE o ESP-IDF** (rúbrica, criterio 3). El firmware usa el *framework* Arduino, así que la herramienta para la entrega y la sustentación es **Arduino IDE**. PlatformIO compila exactamente el mismo código y se usa solo para verificarlo automáticamente.

**Opción A: Arduino IDE** (la que pide el enunciado; **procedimiento aún no ejecutado en un PC**)
1. Instalar el controlador USB de la placa (CP210x o CH340, según el chip junto al conector).
2. Instalar Arduino IDE 2 y, en *Archivo → Preferencias → URLs adicionales*, agregar `https://espressif.github.io/arduino-esp32/package_esp32_index.json`.
3. *Herramientas → Placa → Gestor de tarjetas*: instalar **esp32 de Espressif Systems, versión 4.0.0** (la misma con que compila la integración continua).
4. *Programa → Incluir librería → Gestionar bibliotecas*: instalar **ESP32Servo, versión 3.2.1**. LittleFS viene incluido en el paquete esp32.
5. Abrir `06_firmware/BrazoQLearning/BrazoQLearning.ino`; se abren todas las pestañas del proyecto.
6. *Herramientas*: placa **ESP32 Dev Module**, el puerto COM de la placa y el esquema de particiones por defecto (con partición de datos, necesaria para LittleFS).
7. **Verificar** y después **Subir**. Si se queda en «Connecting…», mantener presionado el botón BOOT.
8. Monitor serie a **115200** baudios con fin de línea «Nueva línea».

**Opción B: PlatformIO** (verificada en `.github/workflows/firmware.yml`: arduino-esp32 4.0.0, ESP32Servo 3.2.1)
```bash
cd 06_firmware
```
```bash
pio run -e esp32dev -t upload && pio device monitor
```

Cuando se verifique, registrar la versión del IDE, del paquete esp32 y de ESP32Servo en `03_electronica/README.md` (Anexo A, A7).

---

# 9. CALIBRACIÓN PASO A PASO
1. **Ángulos de los servos:** `ir 90 90`, `ir 0 0`, `ir 180 0`, `ir 90 150`. Medir los ángulos reales con un transportador; los pulsos ya están calibrados (`servo_hombro_pulsos_us`, `servo_codo_pulsos_us`, D-14), así que con esas mediciones solo se ajustan `offset_*` e `invertir_codo`.
2. **Posición de los objetivos:** llevar el brazo a los estados de llegada calculados en la simulación y comprobar que la punta queda sobre cada botón:

| Objetivo | Comando |
| :---: | :--- |
| P1 | `ir 105 60` |
| P2 | `ir 65 50` |
| P3 | `ir 15 60` |
| P4 | `ir 30 120` |

3. **Umbral de la LDR:** en cada objetivo, `ldr 50` con la punta **sobre** el botón y a unos pasos de distancia, con la luz del cuarto encendida y apagada. Elegir el umbral que separa los dos grupos sin falsos positivos.
4. **Tiempo de asentamiento:** grabar en cámara lenta un paso de 5° y medir cuánto tarda el servo en quedarse quieto.

Después de cada cambio: actualizar el JSON, regenerar `config.h` y volver a cargar.

---

# 10. ENTRENAMIENTO Y REGISTRO DE DATOS
Desde el PC, con el ESP32 conectado por USB (`pip install pyserial`):
```bash
python3 07_validacion/registrar_serial.py --puerto COM5 --etiqueta P2_entrenamiento --operador "Sarah Cabeza" "objetivo P2" "entrenar 100" "evaluar"
```
El archivo queda en `07_validacion/datos_crudos/` con fecha, operador y comandos. Es un **dato crudo**: no se edita. Las curvas se generan después con un script, igual que en la simulación. Según la simulación, **100 episodios por objetivo** bastan, unos 23–39 min por objetivo si cada movimiento dura 0,3 s.

---

# 11. VERIFICACIÓN

| Verificación | Cómo | Estado |
| :--- | :--- | :--- |
| `config.h` coincide con `robot_params.json` | `generar_config_h.py --verificar` (en las pruebas) | ✅ |
| Paridad C++ ↔ Python: cinemática, transiciones, recompensas, fin, actualización de Q, ε | `05_simulacion/tests/test_paridad_firmware.py` compila `entorno.cpp` y `agente.cpp` con g++ | ✅ |
| Compilación para ESP32 | GitHub Actions (`.github/workflows/firmware.yml`, PlatformIO, placa `esp32dev`) | ✅ Compila (2026-12-01) |
| Funcionamiento en la placa | Calibración y entrenamiento con el robot | ⏳ Pendiente |

---

## Notas de diseño

1. **¿Por qué la tabla Q va en RAM y no se usa un modelo más compacto?**
   R./ El enunciado pide Q-Learning tabular en la SRAM. Con 4 acciones y 1147 estados por objetivo, las cuatro tablas en `float` ocupan 71,7 KiB, menos de una cuarta parte de la RAM del ESP32.

2. **¿Por qué se mide la LDR con el LED apagado y encendido?**
   R./ La LDR viaja en la punta y la luz ambiente que recibe cambia con la pose y con la hora. Restar la lectura con el LED apagado aísla la luz del botón. Así un mismo umbral sirve en todas las poses.

3. **¿Por qué un generador aleatorio propio (xorshift32)?**
   R./ Se comporta igual en el ESP32 y en el PC y permite repetir un entrenamiento con la misma semilla (`semilla N`). Al arrancar, el firmware usa una semilla del generador físico del ESP32 (`esp_random`) y la imprime para que quede registrada.

4. **¿Qué pasa si se corta la luz a mitad del entrenamiento?**
   R./ Se pierden como máximo los últimos 9 episodios: la tabla se guarda cada 10. Al encender, `setup()` carga las tablas guardadas y el entrenamiento continúa con el ε correspondiente.
