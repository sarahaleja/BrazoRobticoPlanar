// entorno.cpp — Implementación del MDP (ver 04_modelado/MDP.md). Sin cinemática inversa.
#include "entorno.h"
#include <cmath>

Estado Entorno::estadoInicial() {
  return Estado{(Q1_INICIAL - Q1_MIN) / DQ_DEG, (Q2_INICIAL - Q2_MIN) / DQ_DEG};   // (90°,150°) -> (18,30)
}

void Entorno::reset(int objetivo) {
  obj_ = objetivo;
  s_ = estadoInicial();
  t_ = 0;
}

// [GUIA:cinematica]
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
// [/GUIA]

// [GUIA:dinamica]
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
// [/GUIA]
