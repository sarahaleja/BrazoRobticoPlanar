// entorno.h — El MDP del brazo en C++ (misma lógica que 05_simulacion/entorno.py).
// C++ puro: no depende de Arduino, así que también se compila en el PC para la prueba de paridad.
#pragma once
#include "config.h"

// [GUIA:estado]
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
// [/GUIA]

class Entorno {
 public:
  void reset(int objetivo);                       // brazo en la pose inicial, contador en cero
  Estado estado() const { return s_; }
  int objetivo() const { return obj_; }
  int pasos() const { return t_; }

  // Geometría
  static int q1(const Estado& s) { return Q1_MIN + s.i1 * DQ_DEG; }
  static int q2(const Estado& s) { return Q2_MIN + s.i2 * DQ_DEG; }
  static int indicePlano(const Estado& s) { return s.i1 * N2 + s.i2; }   // fila de la tabla Q
  static Estado estadoInicial();
  static void cinematicaDirecta(const Estado& s, float& x, float& y);
  float distancia(const Estado& s) const;
  float potencial(const Estado& s, bool terminal) const;

  // Dinámica, en dos pasos para poder mover el brazo real entre ellos:
  //  1) siguiente(): qué pose resulta de la acción (sin cambiar nada todavía)
  //  2) completar(): con la pose alcanzada y la lectura del sensor, calcula recompensa y fin
  Estado siguiente(int accion, bool& fuera) const;
  ResultadoPaso completar(const Estado& s_sig, bool fuera, bool ldr_detecta, int modo_exito);

 private:
  Estado s_{0, 0};
  int obj_ = 0;
  int t_ = 0;
};
