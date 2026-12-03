// robot.cpp — Control de servos y lectura del sensor óptico (03_electronica/README.md).
#include "robot.h"

void Robot::iniciar() {
  pinMode(PIN_LED_BOTON, OUTPUT);
  led(false);
  analogReadResolution(12);                       // ADC de 12 bits: 0–4095
  analogSetPinAttenuation(PIN_LDR, ADC_11db);     // rango de entrada hasta ~3,1 V
  hombro_.setPeriodHertz(50);                     // SG90: un pulso cada 20 ms
  codo_.setPeriodHertz(50);
  // Límites de pulso = extremos de la calibración (los servos están invertidos: 0° -> pulso mayor)
  hombro_.attach(PIN_SERVO_HOMBRO, min(PULSOS_HOMBRO_US[0], PULSOS_HOMBRO_US[2]), max(PULSOS_HOMBRO_US[0], PULSOS_HOMBRO_US[2]));
  codo_.attach(PIN_SERVO_CODO, min(PULSOS_CODO_US[0], PULSOS_CODO_US[2]), max(PULSOS_CODO_US[0], PULSOS_CODO_US[2]));
  escribir(Q1_INICIAL, Q2_INICIAL);
  delay(500);
}

// [GUIA:servos]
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
// [/GUIA]

// [GUIA:ldr]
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
// [/GUIA]
