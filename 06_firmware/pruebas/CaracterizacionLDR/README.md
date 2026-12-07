# Firmware de caracterización LDR

Reconstrucción funcional del sketch experimental a partir de los registros de conversación y las consignas finales. No se dispone del archivo .ino original exacto para verificar identidad textual. No compilado ni probado nuevamente en esta revisión. No implementa Q-Learning.

Arduino IDE, ESP32Servo, monitor serie 115200 baudios, nueva línea. GPIO18/19 servos, GPIO34 LDR. LED accionado externamente. Fuente externa de servos con tierra común. Verificar espacio libre antes de energizar: setup ordena (90,90). Los límites angulares no garantizan ausencia de colisiones.

Comandos: P1, P2, P3, C (inicio), L (lectura sin movimiento), o dos ángulos separados por espacio. La lectura es promedio de 20 muestras; el porcentaje es fracción del rango digital, no lux.

Datos asociados: [caracterización experimental](../../../07_validacion/datos_crudos/caracterizacion_ldr/README.md). Los barridos, matrices y ciclos se realizaron mediante comandos manuales. Las gráficas y estadísticas anteriores se calcularon en la conversación; no existía un script Python independiente de procesamiento. No se atribuye a este sketch la generación automática de esas gráficas.
