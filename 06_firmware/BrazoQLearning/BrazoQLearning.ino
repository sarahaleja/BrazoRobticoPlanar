// =====================================================================
// BrazoQLearning.ino — Agente Q-Learning tabular embebido en un ESP32
// Brazo planar 2GDL (2 x SG90), LDR en la punta del eslabón 2, LED en el botón objetivo.
// Diseño de Agentes Inteligentes 2026-2 · Universidad del Cauca
//
// Carpeta compatible con Arduino IDE (sin verificar) y con PlatformIO (06_firmware/platformio.ini, verificado en CI).
// Guía explicada: 06_firmware/README.md · Conexiones: 03_electronica/README.md
// =====================================================================
#include <Arduino.h>
#include "config.h"
#include "entorno.h"
#include "agente.h"
#include "robot.h"
#include "almacenamiento.h"

#define FIRMWARE_VERSION "0.1.0"

// [GUIA:globales]
// Objetos globales. La tabla Q (73 KB) va en memoria estática, no en la pila.
Robot robot;
Entorno entorno;
AgenteQ agente(1);
int objetivo = 1;          // índice del objetivo activo (0 = P1 ... 3 = P4); por defecto P2
bool detener = false;      // se activa con el comando "parar" durante el entrenamiento
// [/GUIA]

// ---------------------------------------------------------------------
// Utilidades de comunicación
// ---------------------------------------------------------------------
static void fin() { Serial.println("FIN"); }   // marca el final de cada comando (para registrar_serial.py)

static void revisarParada() {
  // Permite interrumpir el entrenamiento entre movimientos escribiendo "parar"
  if (Serial.available()) {
    String l = Serial.readStringUntil('\n');
    l.trim();
    if (l == "parar") detener = true;
  }
}

static int buscarObjetivo(const String& nombre) {
  for (int k = 0; k < N_OBJETIVOS; ++k) if (nombre.equalsIgnoreCase(OBJETIVO_NOMBRE[k])) return k;
  return -1;
}

// [GUIA:episodio]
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
// [/GUIA]

// [GUIA:evaluar]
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
// [/GUIA]

static void ayuda() {
  Serial.println(F("# Comandos (terminar con Enter):"));
  Serial.println(F("#  objetivo P1|P2|P3|P4   elegir el objetivo activo"));
  Serial.println(F("#  entrenar N             N episodios de entrenamiento (parar: interrumpe)"));
  Serial.println(F("#  evaluar                recorrido sin exploracion"));
  Serial.println(F("#  ir Q1 Q2               mover a esos angulos (calibracion)"));
  Serial.println(F("#  inicio                 volver a la pose inicial"));
  Serial.println(F("#  ldr [N]                N mediciones diferenciales de la LDR (calibracion)"));
  Serial.println(F("#  guardar | cargar       tabla Q del objetivo activo en flash"));
  Serial.println(F("#  borrar                 reiniciar la tabla del objetivo activo"));
  Serial.println(F("#  semilla N              semilla del generador aleatorio"));
  Serial.println(F("#  estado | soltar | ayuda"));
}

static void estado() {
  Serial.printf("# firmware %s | config %s | objetivo %s | episodios %lu | eps %.3f | q=(%d,%d) | RAM libre %u B\n",
                FIRMWARE_VERSION, CONFIG_HUELLA, OBJETIVO_NOMBRE[objetivo],
                (unsigned long)agente.episodios[objetivo], agente.epsilon(objetivo), robot.q1(), robot.q2(),
                (unsigned)ESP.getFreeHeap());
}

// [GUIA:comandos]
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
// [/GUIA]

void setup() {
  Serial.begin(115200);
  delay(300);
  robot.iniciar();
  if (!iniciarAlmacenamiento()) Serial.println("# aviso: LittleFS no disponible");
  for (int k = 0; k < N_OBJETIVOS; ++k) cargarTabla(agente, k);   // retomar el aprendizaje guardado
  const uint32_t semilla = esp_random();
  agente.sembrar(semilla);
  Serial.printf("# semilla %lu\n", (unsigned long)semilla);
  estado();
  ayuda();
  fin();
}

void loop() {
  if (Serial.available()) ejecutar(Serial.readStringUntil('\n'));
}
