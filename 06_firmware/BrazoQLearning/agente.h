// agente.h — Agente Q-Learning tabular (misma lógica que 05_simulacion/q_learning.py).
// C++ puro: no depende de Arduino.
#pragma once
#include <cstdint>
#include "config.h"

// Generador pseudoaleatorio xorshift32: pequeño, rápido y reproducible a partir de una semilla
class Aleatorio {
 public:
  explicit Aleatorio(uint32_t semilla = 1) { sembrar(semilla); }
  void sembrar(uint32_t semilla) { x_ = semilla ? semilla : 0x9E3779B9u; }
  uint32_t siguiente() { x_ ^= x_ << 13; x_ ^= x_ >> 17; x_ ^= x_ << 5; return x_; }
  float uniforme() { return (siguiente() >> 8) * (1.0f / 16777216.0f); }   // [0, 1)
  int entero(int n) { return static_cast<int>(siguiente() % static_cast<uint32_t>(n)); }  // [0, n)
 private:
  uint32_t x_;
};

// [GUIA:tabla]
// Una tabla Q por objetivo: 4 objetivos x 1147 estados x 4 acciones, en float (4 bytes).
// Memoria: 4 * 1147 * 4 * 4 = 73 408 bytes, en la RAM del ESP32 (~320 KB disponibles).
class AgenteQ {
 public:
  float Q[N_OBJETIVOS][N_ESTADOS][N_ACCIONES];
  uint32_t episodios[N_OBJETIVOS];     // episodios entrenados por objetivo (para el decaimiento de ε)
// [/GUIA]

  explicit AgenteQ(uint32_t semilla = 1);
  void borrar(int objetivo);           // reinicia la tabla de un objetivo a cero
  void sembrar(uint32_t semilla) { rng_.sembrar(semilla); }

  float epsilon(int objetivo) const;   // ε del próximo episodio de ese objetivo
  int accionGreedy(int objetivo, int s);
  int elegirAccion(int objetivo, int s, float eps);
  float actualizar(int objetivo, int s, int a, float r, int s_sig, bool terminal);

 private:
  Aleatorio rng_;
};

// Tamaño de la tabla de un objetivo, en bytes (para guardarla en flash)
constexpr int BYTES_TABLA = N_ESTADOS * N_ACCIONES * static_cast<int>(sizeof(float));
