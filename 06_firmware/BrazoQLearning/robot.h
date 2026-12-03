// robot.h — Hardware: dos servos SG90, LDR en la punta del eslabón 2 y LED en el botón objetivo.
#pragma once
#include <Arduino.h>
#include <ESP32Servo.h>
#include "config.h"

// Lectura diferencial del sensor óptico
struct LecturaLDR {
  int apagado;   // ADC con el LED del botón apagado (solo luz ambiente)
  int encendido; // ADC con el LED encendido (ambiente + LED)
  int delta;     // encendido - apagado: la contribución del LED
};

class Robot {
 public:
  void iniciar();
  void moverA(int q1, int q2);           // movimiento de un paso (rápido) + espera de asentamiento
  void moverSuave(int q1, int q2);       // movimiento lento grado a grado (para volver al inicio)
  int q1() const { return q1_; }
  int q2() const { return q2_; }
  int leerLDR();                         // promedio de LDR_MUESTRAS lecturas ADC (0–4095)
  LecturaLDR medirDiferencial();         // apaga y enciende el LED del botón y resta
  bool detectaObjetivo(LecturaLDR* lectura = nullptr);
  void led(bool encendido) { digitalWrite(PIN_LED_BOTON, encendido ? HIGH : LOW); }
  void soltar();                         // deja de enviar pulsos (servos sin fuerza)

 private:
  int pulsoUs(const int p[3], int angulo_servo) const;
  int anguloServoHombro(int q1) const;
  int anguloServoCodo(int q2) const;
  void escribir(int q1, int q2);
  Servo hombro_, codo_;
  int q1_ = Q1_INICIAL, q2_ = Q2_INICIAL;
};
