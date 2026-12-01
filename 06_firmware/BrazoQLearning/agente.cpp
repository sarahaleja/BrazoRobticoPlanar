// agente.cpp — Q-Learning tabular con política epsilon-greedy (Unidad 2_3, p. 6; Unidad 1_1, p. 16).
#include "agente.h"
#include <cmath>
#include <cstring>

AgenteQ::AgenteQ(uint32_t semilla) : rng_(semilla) {
  memset(Q, 0, sizeof(Q));                 // la tabla empieza en cero: el agente no sabe nada
  memset(episodios, 0, sizeof(episodios));
}

void AgenteQ::borrar(int objetivo) {
  memset(Q[objetivo], 0, sizeof(Q[objetivo]));
  episodios[objetivo] = 0;
}

// [GUIA:epsilon]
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
// [/GUIA]

// [GUIA:actualizar]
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
// [/GUIA]
