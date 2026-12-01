// almacenamiento.h — Guarda y carga las tablas Q en la memoria flash (LittleFS).
// La partición NVS por defecto (20 KB) no alcanza para 73 KB de tablas; LittleFS sí.
#pragma once
#include "agente.h"

bool iniciarAlmacenamiento();
bool guardarTabla(const AgenteQ& agente, int objetivo);
bool cargarTabla(AgenteQ& agente, int objetivo);
bool borrarTablaGuardada(int objetivo);
