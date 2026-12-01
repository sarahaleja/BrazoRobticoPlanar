// paridad.cpp — Ejecuta en el PC la MISMA lógica del firmware (entorno.cpp, agente.cpp) y
// escribe JSON para compararlo con la simulación de Python (05_simulacion/tests/test_paridad_firmware.py).
// Compilar (una línea): g++ -std=c++17 -I 06_firmware/BrazoQLearning 06_firmware/test/paridad/paridad.cpp
//           06_firmware/BrazoQLearning/entorno.cpp 06_firmware/BrazoQLearning/agente.cpp -o paridad
#include <cstdio>
#include "entorno.h"
#include "agente.h"

static AgenteQ agente(7);   // global: la tabla (73 KB) no cabe cómodamente en la pila

int main() {
  Entorno env;
  std::printf("{\"n_estados\":%d,\"n_acciones\":%d,\"s0\":[%d,%d],\n", N_ESTADOS, N_ACCIONES,
              Entorno::estadoInicial().i1, Entorno::estadoInicial().i2);

  // 1) Cinemática directa en algunos estados
  std::printf("\"fk\":[");
  const int muestras[][2] = {{0, 0}, {18, 30}, {21, 12}, {13, 10}, {3, 12}, {6, 24}, {36, 0}};
  for (int i = 0; i < 7; ++i) {
    float x, y;
    Entorno::cinematicaDirecta(Estado{muestras[i][0], muestras[i][1]}, x, y);
    std::printf("%s[%d,%d,%.5f,%.5f]", i ? "," : "", muestras[i][0], muestras[i][1], x, y);
  }
  std::printf("],\n");

  // 2) Secuencia fija de acciones por objetivo (modo de éxito por cinemática directa), con
  //    actualizaciones de Q deterministas: se registran recompensas, fin y valores Q resultantes
  const int secuencia[] = {1, 3, 3, 1, 0, 2, 2, 2, 3, 3, 3, 3, 1, 1, 1, 1, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3,
                           3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 1};
  const int n_sec = sizeof(secuencia) / sizeof(secuencia[0]);
  std::printf("\"secuencias\":{");
  for (int k = 0; k < N_OBJETIVOS; ++k) {
    env.reset(k);
    std::printf("%s\"%s\":[", k ? "," : "", OBJETIVO_NOMBRE[k]);
    for (int t = 0; t < n_sec; ++t) {
      const int s = Entorno::indicePlano(env.estado());
      bool fuera = false;
      const Estado sig = env.siguiente(secuencia[t], fuera);
      const ResultadoPaso r = env.completar(sig, fuera, false, 0);
      agente.actualizar(k, s, secuencia[t], r.recompensa, Entorno::indicePlano(r.s), r.terminado);
      std::printf("%s[%d,%d,%.6f,%d,%d,%.6f]", t ? "," : "", r.s.i1, r.s.i2, r.recompensa, r.terminado ? 1 : 0,
                  r.truncado ? 1 : 0, agente.Q[k][s][secuencia[t]]);
      if (r.terminado) break;
    }
    std::printf("]");
  }
  std::printf("},\n");

  // 3) Decaimiento de epsilon
  std::printf("\"epsilon\":[");
  for (int e = 0; e <= 200; e += 50) {
    agente.episodios[0] = e;
    std::printf("%s[%d,%.6f]", e ? "," : "", e, agente.epsilon(0));
  }
  std::printf("],\"bytes_tablas\":%d}\n", (int)sizeof(agente.Q));
  return 0;
}
