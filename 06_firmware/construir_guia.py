"""Genera 06_firmware/README.md: la guía del firmware explicada por secciones.

Los fragmentos de código se copian del firmware entre las marcas `// [GUIA:nombre]` y
`// [/GUIA]`, así la guía siempre muestra el código real.
Uso: python3 06_firmware/construir_guia.py [--verificar]
"""
import argparse
import re
import sys
from pathlib import Path

FW = Path(__file__).resolve().parent
SRC = FW / "BrazoQLearning"


def fragmentos():
    frag = {}
    for f in sorted(SRC.glob("*.*")):
        if f.suffix not in (".h", ".cpp", ".ino"):
            continue
        for m in re.finditer(r"// \[GUIA:(\w+)\]\n(.*?)// \[/GUIA\]", f.read_text(encoding="utf-8"), re.S):
            frag[m.group(1)] = (f.name, m.group(2).rstrip())
    return frag


def bloque(frag, nombre):
    archivo, codigo = frag[nombre]
    return f"*`BrazoQLearning/{archivo}`*\n```cpp\n{codigo}\n```"


def extracto_config(desde, hasta):
    lineas = (SRC / "config.h").read_text(encoding="utf-8").splitlines()
    i = next(k for k, l in enumerate(lineas) if l.startswith(desde))
    j = next(k for k in range(i + 1, len(lineas)) if lineas[k].startswith(hasta))
    return "*`BrazoQLearning/config.h` (generado)*\n```cpp\n" + "\n".join(lineas[i:j]).rstrip() + "\n```"


PLANTILLA = r"""# Firmware del ESP32: agente Q-Learning embebido

**Proyecto:** Brazo robótico planar de 2 GDL · Diseño de Agentes Inteligentes 2026-2 · Universidad del Cauca

> Esta guía se genera con `python3 06_firmware/construir_guia.py`: los fragmentos de código se copian del firmware, así que siempre coinciden con él. **No editar a mano.**

---

## Objetivos
* Llevar al **ESP32** el mismo agente de **Q-Learning tabular** validado en la simulación (`05_simulacion/`).
* Entender cada parte del código: **configuración, entorno, agente, hardware, almacenamiento y programa principal**.
* **Compilar, cargar, calibrar y entrenar** el robot, y registrar los datos de cada episodio.

## Descripción
El firmware convierte al ESP32 en el agente. En cada movimiento elige una acción con la política ε-greedy, mueve un servo 5°, mide con la **LDR de la punta** si llegó al **LED del botón**, calcula la recompensa y actualiza su **tabla Q**. Las tablas se guardan en la memoria flash, así el aprendizaje no se pierde al apagar.

> 📌 **Estado:** el firmware **compila para el ESP32** (GitHub Actions) y la lógica del agente (`entorno.cpp`, `agente.cpp`) **coincide con la simulación de Python** (prueba de paridad, sección 11). **Todavía no se ha probado en la placa**: compilar no es lo mismo que funcionar. Los parámetros de hardware son provisionales hasta la calibración.

---

# 1. ARQUITECTURA

La carpeta `BrazoQLearning/` es a la vez el *sketch* de Arduino IDE y el código fuente de PlatformIO (compilación verificada solo con PlatformIO).

| Archivo | Responsabilidad | ¿Depende de Arduino? |
| :--- | :--- | :---: |
| `config.h` | Todos los parámetros, **generados** desde `config/robot_params.json` | No |
| `entorno.h / .cpp` | El MDP: estado, cinemática directa, transición, recompensa, fin del episodio | No |
| `agente.h / .cpp` | Tabla Q, política ε-greedy, regla de Q-Learning, generador aleatorio | No |
| `robot.h / .cpp` | Servos SG90 (PWM) y sensor óptico (LDR + LED) | Sí |
| `almacenamiento.h / .cpp` | Guardar y cargar las tablas Q en flash (LittleFS) | Sí |
| `BrazoQLearning.ino` | Programa principal: comandos por serial, episodios, registro de datos | Sí |

`entorno` y `agente` están escritos en **C++ puro**, sin Arduino. Así se compilan también en el PC para compararlos con Python.

Flujo de **un movimiento** durante el entrenamiento:

```mermaid
flowchart LR
  A["Estado s<br/>(q1, q2)"] --> B["Agente: acción a<br/>ε-greedy"]
  B --> C["Entorno: s' = siguiente(a)<br/>¿fuera de rango?"]
  C -->|no| D["Robot: mover servo<br/>y esperar"]
  C -->|sí| E
  D --> E["Robot: medir LDR<br/>LED apagado / encendido"]
  E --> F["Entorno: completar()<br/>recompensa y fin"]
  F --> G["Agente: actualizar Q(s, a)"]
  G -->|¿llegó o 150 movimientos?| A
```

---

# 2. CONFIGURACIÓN: `config.h`

Ningún número está escrito a mano en el firmware. `04_modelado/scripts/generar_config_h.py` lee `config/robot_params.json`, la misma fuente que usa la simulación, y escribe `config.h`. La prueba `test_config_h_sincronizado` falla si alguien cambia el JSON y olvida regenerarlo.

{{CONFIG:// ---- MDP y recompensas|// ---- Exploración}}

El archivo también trae una **huella** (`CONFIG_HUELLA`), un resumen del JSON con el que se generó. Se guarda junto con cada tabla Q: si la configuración cambia, una tabla vieja no se carga por error.

Después de calibrar, el procedimiento es:
1. Editar el valor en `config/robot_params.json` (por ejemplo, `tiempo_asentamiento_ms`).
2. Ejecutar `python3 04_modelado/scripts/generar_config_h.py`.
3. Volver a compilar y cargar.

---

# 3. EL ENTORNO EN C++

## 3.1 Estado y resultado de un movimiento
El estado son los índices $(i_1, i_2)$ de los ángulos ($q = 5° \cdot i$). La fila de la tabla Q es $s = 31\,i_1 + i_2$, la misma fórmula que en Python.

{{GUIA:estado}}

## 3.2 Cinemática directa y potencial de acercamiento
Solo se usa para **estimar** la posición de la punta y calcular el término de acercamiento $F = \gamma\Phi(s') - \Phi(s)$, con $\Phi = -d/10\ \text{mm}$. No hay cinemática inversa.

{{GUIA:cinematica}}

## 3.3 Dinámica en dos pasos
En la simulación, `step()` hace todo de una vez. En el robot, entre calcular la nueva pose y saber si llegó, hay que **mover el servo y leer la LDR**. Por eso la dinámica se divide en dos:
* `siguiente(a)`: qué pose resulta de la acción. Si saldría del rango, el brazo no se mueve.
* `completar(...)`: con la pose alcanzada y la lectura del sensor, calcula la recompensa ($-1$ por movimiento, $-5$ por el tope, $+100$ al llegar, más el acercamiento) y decide si el episodio terminó.

{{GUIA:dinamica}}

`modo_exito` define qué significa «llegó»: **0** por cinemática directa (simulación y prueba de paridad), **1** por la LDR (robot, decisión D-12) o **2** si coinciden ambos.

---

# 4. EL AGENTE Q-LEARNING

## 4.1 La tabla Q en memoria
{{GUIA:tabla}}

Las cuatro tablas ocupan **73 408 bytes (71,7 KiB)** en la RAM. El ESP32 tiene unos 320 KiB de RAM de datos, así que caben con margen. Se declaran como objeto **global** porque en la pila de una función no caben.

## 4.2 Exploración y explotación (ε-greedy)
$\varepsilon_k = \max(0{,}05,\ 0{,}98^k)$, donde $k$ es el número de episodios ya entrenados **de ese objetivo**. Si hay empate entre las mejores acciones, se elige una al azar, igual que en Python.

{{GUIA:epsilon}}

## 4.3 Regla de actualización
$$Q(s,a) \leftarrow Q(s,a) + \alpha\,\big[r + \gamma \max_{a'} Q(s',a') - Q(s,a)\big]$$

{{GUIA:actualizar}}

Un **truncamiento** (150 movimientos sin llegar) **no** es terminal: se sigue usando $Q(s')$, porque el brazo no llegó a una situación sin futuro.

---

# 5. HARDWARE: SERVOS Y SENSOR ÓPTICO

## 5.1 Servos
El ángulo del modelo se convierte en el ángulo del servo (offset y sentido, por calibrar) y luego en un ancho de pulso. Los ángulos se **saturan** por software, así que nunca se ordena uno fuera del rango.

{{GUIA:servos}}

## 5.2 LDR y LED: medición diferencial
La LDR va en la punta y se mueve, así que la luz ambiente que recibe cambia con la pose. El firmware mide con el LED del botón **apagado** y **encendido**, y usa la diferencia. Detalles del circuito en `03_electronica/README.md`.

{{GUIA:ldr}}

---

# 6. ALMACENAMIENTO EN FLASH

La partición NVS por defecto (unos 20 KiB) es más pequeña que las tablas (71,7 KiB). Por eso se usa **LittleFS**, un sistema de archivos en la flash, con un archivo por objetivo (`/q_P1.bin`, …).

{{GUIA:almacenamiento}}

Para no desgastar la flash, la tabla se guarda **cada 10 episodios** y al terminar el comando `entrenar`, **nunca en cada movimiento**.

---

# 7. PROGRAMA PRINCIPAL

## 7.1 Objetos globales
{{GUIA:globales}}

## 7.2 Un episodio de entrenamiento en el robot
Es el mismo bucle de la simulación: elegir acción → mover → medir → recompensa → actualizar. Al final se imprime **una línea CSV por episodio**.

{{GUIA:episodio}}

## 7.3 Evaluación sin exploración
{{GUIA:evaluar}}

## 7.4 Comandos por el monitor serial (115200 baudios, terminar con Enter)
{{GUIA:comandos}}

| Comando | Qué hace |
| :--- | :--- |
| `objetivo P1` … `P4` | Elige el objetivo activo (cada uno tiene su propia tabla Q) |
| `entrenar 100` | Entrena 100 episodios; escribir `parar` los interrumpe entre movimientos |
| `evaluar` | Recorre la política aprendida sin explorar e imprime la trayectoria |
| `ir 105 60` | Mueve el brazo a esos ángulos (para calibrar) |
| `inicio` | Vuelve a la pose inicial (90°, 150°) |
| `ldr 20` | 20 mediciones diferenciales de la LDR (para calibrar el umbral) |
| `guardar` / `cargar` / `borrar` | Tabla Q del objetivo activo en flash |
| `semilla 123` | Fija la semilla del generador aleatorio (reproducibilidad) |
| `estado` / `soltar` / `ayuda` | Información, servos sin fuerza, lista de comandos |

## 7.5 Formato de los datos
| Prefijo | Campos | Uso |
| :--- | :--- | :--- |
| `EP` | objetivo, episodio, movimientos, recompensa acumulada, éxito, ε, distancia FK [mm], Δ LDR, duración [ms], choques con el tope | Curvas de aprendizaje **experimentales** |
| `EV` | objetivo, movimientos, éxito, distancia FK [mm], Δ LDR | Resultado de `evaluar` |
| `TR` | q1, q2 | Trayectoria de `evaluar` (para dibujarla) |
| `LDR` | lectura apagado, encendido, Δ, q1, q2 | Calibración del sensor |
| `#` | texto | Mensajes; no son datos |
| `FIN` | — | Fin de cada comando |

---

# 8. COMPILAR Y CARGAR

El enunciado exige código C/C++ para **Arduino IDE o ESP-IDF** (rúbrica, criterio 3). El firmware usa el *framework* Arduino, así que la herramienta para la entrega y la sustentación es **Arduino IDE**. PlatformIO compila exactamente el mismo código y se usa solo para verificarlo automáticamente.

**Opción A: Arduino IDE** (la que pide el enunciado; **procedimiento aún no ejecutado en un PC**)
1. Instalar el controlador USB de la placa (CP210x o CH340, según el chip junto al conector).
2. Instalar Arduino IDE 2 y, en *Archivo → Preferencias → URLs adicionales*, agregar `https://espressif.github.io/arduino-esp32/package_esp32_index.json`.
3. *Herramientas → Placa → Gestor de tarjetas*: instalar **esp32 de Espressif Systems, versión 4.0.0** (la misma con que compila la integración continua).
4. *Programa → Incluir librería → Gestionar bibliotecas*: instalar **ESP32Servo, versión 3.2.1**. LittleFS viene incluido en el paquete esp32.
5. Abrir `06_firmware/BrazoQLearning/BrazoQLearning.ino`; se abren todas las pestañas del proyecto.
6. *Herramientas*: placa **ESP32 Dev Module**, el puerto COM de la placa y el esquema de particiones por defecto (con partición de datos, necesaria para LittleFS).
7. **Verificar** y después **Subir**. Si se queda en «Connecting…», mantener presionado el botón BOOT.
8. Monitor serie a **115200** baudios con fin de línea «Nueva línea».

**Opción B: PlatformIO** (verificada en `.github/workflows/firmware.yml`: arduino-esp32 4.0.0, ESP32Servo 3.2.1)
```bash
cd 06_firmware
```
```bash
pio run -e esp32dev -t upload && pio device monitor
```

Cuando se verifique, registrar la versión del IDE, del paquete esp32 y de ESP32Servo en `03_electronica/README.md` (Anexo A, A7).

---

# 9. CALIBRACIÓN PASO A PASO
1. **Ángulos de los servos:** `ir 90 90`, `ir 0 0`, `ir 180 0`, `ir 90 150`. Medir los ángulos reales con un transportador; los pulsos ya están calibrados (`servo_hombro_pulsos_us`, `servo_codo_pulsos_us`, D-14), así que con esas mediciones solo se ajustan `offset_*` e `invertir_codo`.
2. **Posición de los objetivos:** llevar el brazo a los estados de llegada calculados en la simulación y comprobar que la punta queda sobre cada botón:

| Objetivo | Comando |
| :---: | :--- |
| P1 | `ir 105 60` |
| P2 | `ir 65 50` |
| P3 | `ir 15 60` |
| P4 | `ir 30 120` |

3. **Umbral de la LDR:** en cada objetivo, `ldr 50` con la punta **sobre** el botón y a unos pasos de distancia, con la luz del cuarto encendida y apagada. Elegir el umbral que separa los dos grupos sin falsos positivos.
4. **Tiempo de asentamiento:** grabar en cámara lenta un paso de 5° y medir cuánto tarda el servo en quedarse quieto.

Después de cada cambio: actualizar el JSON, regenerar `config.h` y volver a cargar.

---

# 10. ENTRENAMIENTO Y REGISTRO DE DATOS
Desde el PC, con el ESP32 conectado por USB (`pip install pyserial`):
```bash
python3 07_validacion/registrar_serial.py --puerto COM5 --etiqueta P2_entrenamiento --operador "Sarah Cabeza" "objetivo P2" "entrenar 100" "evaluar"
```
El archivo queda en `07_validacion/datos_crudos/` con fecha, operador y comandos. Es un **dato crudo**: no se edita. Las curvas se generan después con un script, igual que en la simulación. Según la simulación, **100 episodios por objetivo** bastan, unos 23–39 min por objetivo si cada movimiento dura 0,3 s.

---

# 11. VERIFICACIÓN

| Verificación | Cómo | Estado |
| :--- | :--- | :--- |
| `config.h` coincide con `robot_params.json` | `generar_config_h.py --verificar` (en las pruebas) | ✅ |
| Paridad C++ ↔ Python: cinemática, transiciones, recompensas, fin, actualización de Q, ε | `05_simulacion/tests/test_paridad_firmware.py` compila `entorno.cpp` y `agente.cpp` con g++ | ✅ |
| Compilación para ESP32 | GitHub Actions (`.github/workflows/firmware.yml`, PlatformIO, placa `esp32dev`) | ✅ Compila (2026-12-01) |
| Funcionamiento en la placa | Calibración y entrenamiento con el robot | ⏳ Pendiente |

---

## Notas de diseño

1. **¿Por qué la tabla Q va en RAM y no se usa un modelo más compacto?**
   R./ El enunciado pide Q-Learning tabular en la SRAM. Con 4 acciones y 1147 estados por objetivo, las cuatro tablas en `float` ocupan 71,7 KiB, menos de una cuarta parte de la RAM del ESP32.

2. **¿Por qué se mide la LDR con el LED apagado y encendido?**
   R./ La LDR viaja en la punta y la luz ambiente que recibe cambia con la pose y con la hora. Restar la lectura con el LED apagado aísla la luz del botón. Así un mismo umbral sirve en todas las poses.

3. **¿Por qué un generador aleatorio propio (xorshift32)?**
   R./ Se comporta igual en el ESP32 y en el PC y permite repetir un entrenamiento con la misma semilla (`semilla N`). Al arrancar, el firmware usa una semilla del generador físico del ESP32 (`esp_random`) y la imprime para que quede registrada.

4. **¿Qué pasa si se corta la luz a mitad del entrenamiento?**
   R./ Se pierden como máximo los últimos 9 episodios: la tabla se guarda cada 10. Al encender, `setup()` carga las tablas guardadas y el entrenamiento continúa con el ε correspondiente.
"""


def construir():
    frag = fragmentos()
    texto = re.sub(r"\{\{GUIA:(\w+)\}\}", lambda m: bloque(frag, m.group(1)), PLANTILLA)
    texto = re.sub(r"\{\{CONFIG:(.+?)\|(.+?)\}\}", lambda m: extracto_config(m.group(1), m.group(2)), texto)
    return texto


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--verificar", action="store_true")
    a = ap.parse_args()
    nuevo = construir()
    destino = FW / "README.md"
    if a.verificar:
        ok = destino.exists() and destino.read_text(encoding="utf-8") == nuevo
        print("README del firmware sincronizado" if ok else "README del firmware desactualizado: regenerar")
        sys.exit(0 if ok else 1)
    destino.write_text(nuevo, encoding="utf-8")
    print("Escrito", destino.name)
