# Caracterización experimental de la LDR

Datos comunicados por la operadora durante las pruebas del brazo físico. Se conservan los valores ADC originales, sin normalización ni sustitución. Los ángulos son consignas, no mediciones independientes de posición.

## Condiciones
- LED en extremo del eslabón 2; LDR fija en el objetivo correspondiente.
- Divisor LDR a 3,3 V con resistencia de 10 kΩ a tierra; ADC GPIO34, 12 bits (0–4095).
- Servos GPIO18 y GPIO19, PWM 50 Hz; calibración S1: 0/90/≈171 grados = 2420/1420/500 µs; S2: 0/90/180 = 2390/1420/570 µs.
- Firmware de prueba descrito en conversación: espera de 1000 ms tras movimiento, promedio de 20 lecturas separadas por 5 ms. No se dispone de las 20 muestras individuales.
- Referencias P1 (76.95,26.10), P2 (113,45), P3 (108,163); inicio (90,90).
- Iluminación ambiental no controlada; no se registraron marcas temporales por lectura ni mediciones de lux.

## Archivos
- iluminacion_ambiental.csv: 15 lecturas, LED apagado. P2 usa la serie corregida explícitamente por la operadora.
- led_encendido.csv: 15 lecturas iniciales.
- barrido_servo1.csv y barrido_servo2.csv: 33 lecturas cada uno, LED encendido. P3 servo 2 termina en +12 grados por límite operativo de 175 grados.
- caracterizacion_conjunta.csv: 75 celdas, 27 reutilizadas de los barridos y 48 nuevas. La columna procedencia identifica el origen. En el centro se utiliza el barrido del servo 1 (más reciente); las otras lecturas se conservan en sus archivos.
- reproducibilidad.csv: 15 ciclos, dos lecturas por ciclo.

Total: 174 registros ADC independientes en el sentido de no duplicar las celdas reutilizadas; esto no implica independencia estadística. Saturación a 4095 no demuestra precisión mecánica. No son resultados de entrenamiento Q-Learning.

Fuente: registros de conversación del proyecto; P1 y P2 recuperados del contexto disponible, P3 de los mensajes de la sesión. No se dispone de un archivo original de captura serial completo para cotejo independiente. Los ángulos de las mallas se reconstruyen a partir de las consignas registradas. No se modifican los archivos históricos.
