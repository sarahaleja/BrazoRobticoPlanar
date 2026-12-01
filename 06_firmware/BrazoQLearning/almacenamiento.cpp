// almacenamiento.cpp — Una tabla por archivo (/q_P1.bin ...) con cabecera de verificación.
#include "almacenamiento.h"
#include <Arduino.h>
#include <LittleFS.h>

// [GUIA:almacenamiento]
// Cabecera: si cambia la configuración (estados, acciones, recompensas), la tabla guardada ya no es válida
struct Cabecera {
  uint32_t magia;          // identifica el formato
  char huella[16];         // CONFIG_HUELLA de config.h al guardar
  uint32_t episodios;      // episodios entrenados de este objetivo
};
static const uint32_t MAGIA = 0x51544231;   // "QTB1"

static String ruta(int objetivo) { return String("/q_") + OBJETIVO_NOMBRE[objetivo] + ".bin"; }

bool iniciarAlmacenamiento() { return LittleFS.begin(true); }   // true: formatea si no existe

bool guardarTabla(const AgenteQ& agente, int objetivo) {
  File f = LittleFS.open(ruta(objetivo), "w");
  if (!f) return false;
  Cabecera c{MAGIA, {0}, agente.episodios[objetivo]};
  strncpy(c.huella, CONFIG_HUELLA, sizeof(c.huella) - 1);
  bool ok = f.write(reinterpret_cast<const uint8_t*>(&c), sizeof(c)) == sizeof(c) &&
            f.write(reinterpret_cast<const uint8_t*>(agente.Q[objetivo]), BYTES_TABLA) == BYTES_TABLA;
  f.close();
  return ok;
}

bool cargarTabla(AgenteQ& agente, int objetivo) {
  File f = LittleFS.open(ruta(objetivo), "r");
  if (!f) return false;
  Cabecera c;
  bool ok = f.read(reinterpret_cast<uint8_t*>(&c), sizeof(c)) == sizeof(c) && c.magia == MAGIA &&
            strncmp(c.huella, CONFIG_HUELLA, sizeof(c.huella) - 1) == 0;   // misma configuración
  if (ok) ok = f.read(reinterpret_cast<uint8_t*>(agente.Q[objetivo]), BYTES_TABLA) == BYTES_TABLA;
  f.close();
  if (ok) agente.episodios[objetivo] = c.episodios;
  else agente.borrar(objetivo);           // tabla inválida o de otra configuración: empezar de cero
  return ok;
}
// [/GUIA]

bool borrarTablaGuardada(int objetivo) { return LittleFS.remove(ruta(objetivo)); }
