// =====================================================================
// PruebaBrazoTablero.ino — Prueba de los dos servos juntos sobre el tablero
// de 4 posiciones (Tablero_4pos_plantilla.pdf). SIN aprendizaje: solo mueve el
// brazo a poses fijas y reporta dónde DEBERÍA quedar la punta (cinemática directa).
//
// Origen de los valores:
//  - Pulsos 0°/90°/180°: calibración de la propietaria (D-14, config/robot_params.json).
//  - Poses de P1–P4: malla de 5° más cercana a cada objetivo, buscada con cinemática
//    directa (04_modelado/scripts/alcanzabilidad_resultado.json). Resultado TEÓRICO.
//  - OFFSET_* / INVERTIR_*: PROVISIONALES (0 / false) hasta medir el montaje (D-05).
//
// Monitor serie: 115200 baudios, fin de línea "Nueva línea".
// Comandos:
//   P1 P2 P3 P4        -> va a la pose del objetivo (ángulos del modelo)
//   inicio             -> pose inicial (90°, 150°)
//   q <q1> <q2>        -> ángulos del MODELO (q1 0–180, q2 0–150)
//   s <a1> <a2>        -> ángulos de los SERVOS sin offset ni inversión (para medir el montaje)
//   estado             -> muestra ángulos, pulsos y posición teórica de la punta
//   soltar             -> deja de enviar pulsos (servos sin fuerza)
// =====================================================================
#include <ESP32Servo.h>
#include <math.h>

// ---- Pines (03_electronica/README.md) --------------------------------
const int PIN_HOMBRO = 18;
const int PIN_CODO   = 19;

// ---- Calibración de pulsos [us] para 0°, 90°, 180° del servo (D-14) ---
const int PULSOS_HOMBRO[3] = {2500, 1610, 580};
const int PULSOS_CODO[3]   = {2500, 1580, 570};

// ---- Relación servo <-> modelo (PROVISIONAL, ajustar tras medir; D-05) -
// servo = q + OFFSET; si INVERTIR, servo = 180 - (q + OFFSET)
const int  OFFSET_HOMBRO   = 0;
const bool INVERTIR_HOMBRO = false;   // (el firmware principal aún no tiene esta opción)
const int  OFFSET_CODO     = 0;
const bool INVERTIR_CODO   = false;

// ---- Modelo ------------------------------------------------------------
const float L1 = 100.0, L2 = 100.0;            // mm
const int Q1_MIN = 0, Q1_MAX = 180, Q2_MIN = 0, Q2_MAX = 150;
const int Q1_INICIAL = 90, Q2_INICIAL = 150;

struct Objetivo { const char* nombre; float x, y; int q1, q2; };
const Objetivo OBJ[4] = {
  {"P1", -120, 120, 105,  60},
  {"P2",    0, 180,  65,  50},
  {"P3",  120, 120,  15,  60},
  {"P4",    0, 100,  30, 120},
};

Servo hombro, codo;
int a1 = 0, a2 = 0;          // ángulos actuales de los servos [°]
bool modoServo = false;      // true si la última orden fue "s" (sin modelo)

int pulsoUs(const int p[3], float a) {
  a = constrain(a, 0.0f, 180.0f);
  float pulso = (a <= 90.0f) ? p[0] + (p[1] - p[0]) * a / 90.0f
                             : p[1] + (p[2] - p[1]) * (a - 90.0f) / 90.0f;
  return (int)lroundf(pulso);
}
int servoHombro(int q1) { int a = q1 + OFFSET_HOMBRO; if (INVERTIR_HOMBRO) a = 180 - a; return constrain(a, 0, 180); }
int servoCodo(int q2)   { int a = q2 + OFFSET_CODO;   if (INVERTIR_CODO)   a = 180 - a; return constrain(a, 0, 180); }
// Inversas de las anteriores (solo para reportar q a partir del ángulo del servo)
int qDeHombro(int a) { if (INVERTIR_HOMBRO) a = 180 - a; return a - OFFSET_HOMBRO; }
int qDeCodo(int a)   { if (INVERTIR_CODO)   a = 180 - a; return a - OFFSET_CODO; }

void escribir(int s1, int s2) {
  a1 = s1; a2 = s2;
  hombro.writeMicroseconds(pulsoUs(PULSOS_HOMBRO, a1));
  codo.writeMicroseconds(pulsoUs(PULSOS_CODO, a2));
}
// Movimiento suave, grado a grado en los dos servos a la vez
void moverServos(int s1, int s2) {
  s1 = constrain(s1, 0, 180); s2 = constrain(s2, 0, 180);
  if (!hombro.attached()) { hombro.attach(PIN_HOMBRO, 570, 2500); codo.attach(PIN_CODO, 570, 2500); }
  while (a1 != s1 || a2 != s2) {
    escribir(a1 + (s1 > a1) - (s1 < a1), a2 + (s2 > a2) - (s2 < a2));
    delay(15);
  }
  delay(300);
}
void moverModelo(int q1, int q2) {
  q1 = constrain(q1, Q1_MIN, Q1_MAX);       // saturación por software
  q2 = constrain(q2, Q2_MIN, Q2_MAX);
  modoServo = false;
  moverServos(servoHombro(q1), servoCodo(q2));
}

void estado() {
  int q1 = qDeHombro(a1), q2 = qDeCodo(a2);
  float r1 = radians(q1), r12 = radians(q1 + q2);
  float x = L1 * cos(r1) + L2 * cos(r12), y = L1 * sin(r1) + L2 * sin(r12);   // cinemática directa
  Serial.printf("Servos: hombro %d° (%d us), codo %d° (%d us)\n", a1, pulsoUs(PULSOS_HOMBRO, a1), a2, pulsoUs(PULSOS_CODO, a2));
  Serial.printf("Modelo: q1 = %d°, q2 = %d°  ->  punta TEÓRICA en (%.1f, %.1f) mm\n", q1, q2, x, y);
  for (const auto& o : OBJ)
    Serial.printf("   distancia a %s (%.0f, %.0f): %.1f mm\n", o.nombre, o.x, o.y, hypot(x - o.x, y - o.y));
  if (modoServo) Serial.println("   (orden 's': q calculado con los OFFSET/INVERTIR actuales, todavía provisionales)");
  Serial.println("Mide con una regla dónde quedó la punta REAL y anótalo.");
}

void setup() {
  Serial.begin(115200);
  delay(300);
  hombro.setPeriodHertz(50);
  codo.setPeriodHertz(50);
  hombro.attach(PIN_HOMBRO, 570, 2500);
  codo.attach(PIN_CODO, 570, 2500);
  a1 = servoHombro(Q1_INICIAL); a2 = servoCodo(Q2_INICIAL);
  escribir(a1, a2);                         // pose inicial
  delay(500);
  Serial.println("\n=== Prueba del brazo sobre el tablero (sin aprendizaje) ===");
  Serial.println("Comandos: P1 P2 P3 P4 | inicio | q <q1> <q2> | s <a1> <a2> | estado | soltar");
  estado();
}

void loop() {
  if (!Serial.available()) return;
  String l = Serial.readStringUntil('\n');
  l.trim(); l.toUpperCase();
  if (l.length() == 0) return;
  int u, v;
  if (l.length() == 2 && l[0] == 'P' && l[1] >= '1' && l[1] <= '4') {
    const Objetivo& o = OBJ[l[1] - '1'];
    Serial.printf("-> %s (%.0f, %.0f) mm con q = (%d°, %d°)\n", o.nombre, o.x, o.y, o.q1, o.q2);
    moverModelo(o.q1, o.q2); estado();
  } else if (l == "INICIO") {
    moverModelo(Q1_INICIAL, Q2_INICIAL); estado();
  } else if (sscanf(l.c_str(), "Q %d %d", &u, &v) == 2) {
    if (u < Q1_MIN || u > Q1_MAX || v < Q2_MIN || v > Q2_MAX) { Serial.println("ERROR: q1 0–180, q2 0–150"); return; }
    moverModelo(u, v); estado();
  } else if (sscanf(l.c_str(), "S %d %d", &u, &v) == 2) {
    if (u < 0 || u > 180 || v < 0 || v > 180) { Serial.println("ERROR: ángulos de servo 0–180"); return; }
    modoServo = true; moverServos(u, v); estado();
  } else if (l == "ESTADO") {
    estado();
  } else if (l == "SOLTAR") {
    hombro.detach(); codo.detach(); Serial.println("Servos sin fuerza. Cualquier movimiento los vuelve a activar.");
  } else {
    Serial.println("Comando no reconocido.");
  }
}
