# Reproducción de la caracterización experimental

Los sketches CalibracionServo1, CalibracionServo2, CalibracionServosJuntos y PruebaLDR son reconstrucciones funcionales de las pruebas previas, con límites finales conocidos; no copias textuales verificadas. Conservar los sketches históricos. No se han recompilado. Calibrar sin eslabones ni carga, detener ante bloqueo o ruido; los límites PWM son exploratorios y no garantizan seguridad mecánica. Alimentación externa de servos y tierra común. Monitor serie 115200, nueva línea. Individual: + / - (5 µs), P, C o pulso entero; conjunto: 1+/1-/2+/2- (10 µs), P, C o dos pulsos. PruebaLDR: divisor 3.3 V, LDR hacia alimentación y 10 kΩ hacia tierra.

El sketch CaracterizacionLDR permite consignas angulares y lecturas. Los barridos y matrices originales se ejecutaron manualmente, no mediante un programa automático. El generador posterior reproduce las consignas (matriz: 16 nuevas por objetivo; las otras nueve se reutilizan). No abre el puerto serial.

Desde la raíz del repositorio:

```sh
python 07_validacion/generar_comandos_ldr.py P3 matriz
python -m pip install numpy pandas matplotlib
python 07_validacion/analizar_caracterizacion_ldr.py
```

El análisis genera mapas de calor, superficies 3D (conexión de muestras, no mediciones intermedias), curvas de barridos, gráficos de repetibilidad, matrices CSV, estadísticas y máximos locales de cuatro vecinos. No modifica los datos crudos. La escala cromática es común, 1400–4095 ADC. La saturación impide inferir precisión mecánica. Los scripts de Python son nuevos, no los programas originales de adquisición. No se ha ejecutado el análisis en esta revisión; las imágenes se generan al ejecutarlo. No se entrena ningún agente.
