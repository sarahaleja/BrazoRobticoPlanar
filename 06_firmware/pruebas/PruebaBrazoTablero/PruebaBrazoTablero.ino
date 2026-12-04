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
// Ajuste del montaje (si la punta NO cae en el círculo):
//   h <n>  /  c <n>    -> mueve el hombro / codo n grados de servo (ej.: h 2, h -1, c -3)
//   anotar P1          -> guarda los ángulos de servo actuales como "la punta está sobre P1"
//   ajuste             -> con 2 o más objetivos anotados calcula OFFSET_* e INVERTIR_*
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
// Pega aquí los valores que imprime el comando "ajuste" y vuelve a subir el sketch.
int  OFFSET_HOMBRO   = 0;
bool INVERTIR_HOMBRO = false;   // (el firmware principal aún no tiene esta opción)
int  OFFSET_CODO     = 0;
bool INVERTIR_CODO   = false;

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
int anotado[4][2]; bool hayAnotado[4] = {false, false, false, false};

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

// Ajuste del montaje: para cada articulación prueba las dos hipótesis
//   normal:    servo = q + off          -> off_i = servo_i - q_i
//   invertido: servo = 180 - (q + off)  -> off_i = 180 - servo_i - q_i
// y elige la de menor dispersión. q_i son las poses de la tabla (no se usa cinemática inversa).
void ajustarArticulacion(const char* nombre, int eje) {
  float suma[2] = {0, 0}, n = 0, off[2][4]; int k = 0;
  for (int i = 0; i < 4; ++i) if (hayAnotado[i]) {
    int q = eje == 0 ? OBJ[i].q1 : OBJ[i].q2, a = anotado[i][eje];
    off[0][k] = a - q; off[1][k] = 180 - a - q;
    suma[0] += off[0][k]; suma[1] += off[1][k]; ++k; n += 1;
  }
  float media[2], peor[2];
  for (int h = 0; h < 2; ++h) {
    media[h] = suma[h] / n; peor[h] = 0;
    for (int j = 0; j < k; ++j) peor[h] = fmaxf(peor[h], fabsf(off[h][j] - media[h]));
  }
  int h = peor[1] < peor[0] ? 1 : 0;
  Serial.printf("  %s: normal -> offset %.1f° (residuo máx. %.1f°) | invertido -> offset %.1f° (residuo máx. %.1f°)\n",
                nombre, media[0], peor[0], media[1], peor[1]);
  Serial.printf("     elegido: %s, offset %d°%s\n", h ? "INVERTIDO" : "normal", (int)lroundf(media[h]),
                peor[h] > 5 ? "  ¡residuo > 5°: revisar montaje, L1/L2 o la posición del tablero!" : "");
  if (eje == 0) { OFFSET_HOMBRO = lroundf(media[h]); INVERTIR_HOMBRO = h; }
  else          { OFFSET_CODO   = lroundf(media[h]); INVERTIR_CODO   = h; }
}
void ajuste() {
  int n = 0; for (bool b : hayAnotado) n += b;
  if (n < 2) { Serial.println("Anota al menos 2 objetivos (mejor los 4) con 'anotar Pk'."); return; }
  Serial.printf("Ajuste con %d objetivos anotados:\n", n);
  ajustarArticulacion("Hombro", 0);
  ajustarArticulacion("Codo  ", 1);
  Serial.println("Valores aplicados en esta sesión. Para dejarlos fijos, copia en el sketch:");
  Serial.printf("  int  OFFSET_HOMBRO   = %d;\n  bool INVERTIR_HOMBRO = %s;\n  int  OFFSET_CODO     = %d;\n  bool INVERTIR_CODO   = %s;\n",
                OFFSET_HOMBRO, INVERTIR_HOMBRO ? "true" : "false", OFFSET_CODO, INVERTIR_CODO ? "true" : "false");
  Serial.println("Y envíaselos al equipo para robot_params.json (D-05). Prueba ahora P1..P4.");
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
  Serial.println("Ajuste:   h <n> | c <n> | anotar P1..P4 | ajuste");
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
  } else if (sscanf(l.c_str(), "H %d", &u) == 1) {
    modoServo = true; moverServos(a1 + u, a2); estado();
  } else if (sscanf(l.c_str(), "C %d", &u) == 1) {
    modoServo = true; moverServos(a1, a2 + u); estado();
  } else if (l.startsWith("ANOTAR P") && l.length() == 9 && l[8] >= '1' && l[8] <= '4') {
    int i = l[8] - '1'; anotado[i][0] = a1; anotado[i][1] = a2; hayAnotado[i] = true;
    Serial.printf("Anotado %s: servo hombro %d°, servo codo %d° (pose de la tabla: q = %d°, %d°)\n",
                  OBJ[i].nombre, a1, a2, OBJ[i].q1, OBJ[i].q2);
  } else if (l == "AJUSTE") {
    ajuste();
  } else if (l == "ESTADO") {
    estado();
  } else if (l == "SOLTAR") {
    hombro.detach(); codo.detach(); Serial.println("Servos sin fuerza. Cualquier movimiento los vuelve a activar.");
  } else {
    Serial.println("Comando no reconocido.");
  }
}
