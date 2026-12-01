"""Registrador de datos EXPERIMENTALES del ESP32 (se ejecuta en el PC conectado por USB).

Envía comandos al firmware y guarda, sin modificarlas, todas las líneas que responde
en 07_validacion/datos_crudos/<fecha>_<etiqueta>.csv, con una cabecera de metadatos.

Requiere: pip install pyserial
Ejemplos:
    python3 07_validacion/registrar_serial.py --puerto COM5 --etiqueta P2_entrenamiento \
        --operador "Sarah Cabeza" "objetivo P2" "entrenar 100" "evaluar"
    python3 07_validacion/registrar_serial.py --puerto /dev/ttyUSB0 --etiqueta ldr_P1 "ir 105 60" "ldr 50"

Cada comando termina cuando el firmware imprime FIN. Ctrl+C envía "parar" y cierra el archivo.
"""
import argparse
import sys
import time
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--puerto", required=True, help="COM5 (Windows) o /dev/ttyUSB0 (Linux/Mac)")
    ap.add_argument("--etiqueta", required=True, help="nombre corto del experimento, p. ej. P2_entrenamiento")
    ap.add_argument("--operador", default="", help="quién opera el robot")
    ap.add_argument("--baudios", type=int, default=115200)
    ap.add_argument("comandos", nargs="+", help='comandos del firmware, p. ej. "objetivo P2" "entrenar 100"')
    a = ap.parse_args()
    try:
        import serial
    except ImportError:
        sys.exit("Falta pyserial: pip install pyserial")

    salida = RAIZ / "07_validacion" / "datos_crudos" / f"{datetime.now():%Y-%m-%d_%H%M%S}_{a.etiqueta}.csv"
    salida.parent.mkdir(parents=True, exist_ok=True)
    with serial.Serial(a.puerto, a.baudios, timeout=1) as sp, open(salida, "w", encoding="utf-8") as f:
        f.write(f"# tipo: EXPERIMENTAL\n# fecha: {datetime.now().isoformat(timespec='seconds')}\n")
        f.write(f"# operador: {a.operador}\n# puerto: {a.puerto}\n# comandos: {' | '.join(a.comandos)}\n")
        time.sleep(2.0)                      # el ESP32 se reinicia al abrir el puerto
        sp.reset_input_buffer()
        try:
            for cmd in ["estado"] + a.comandos:
                sp.write((cmd + "\n").encode())
                f.write(f"> {cmd}\n")
                while True:
                    linea = sp.readline().decode(errors="replace").rstrip()
                    if not linea:
                        continue
                    f.write(linea + "\n")
                    f.flush()
                    if linea.startswith(("EP,", "EV,", "#")):
                        print(linea)
                    if linea == "FIN":
                        break
        except KeyboardInterrupt:
            sp.write(b"parar\n")
            f.write("# interrumpido por el operador\n")
    print("Datos guardados en", salida.relative_to(RAIZ))


if __name__ == "__main__":
    main()
