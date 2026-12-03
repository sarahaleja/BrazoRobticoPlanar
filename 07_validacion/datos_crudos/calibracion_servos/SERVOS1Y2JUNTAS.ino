
#include <ESP32Servo.h>

Servo servo1;
Servo servo2;

// Pines
const int PIN_SERVO1 = 18;
const int PIN_SERVO2 = 19;

// Calibracion del servo 1
const int PWM1_0   = 2500;
const int PWM1_90  = 1610;
const int PWM1_180 = 580;

// Calibracion del servo 2
const int PWM2_0   = 2500;
const int PWM2_90  = 1580;
const int PWM2_180 = 570;

// Funcion de calibracion angular
int anguloAPWM(float angulo, int p0, int p90, int p180) {

  float pulso;

  if (angulo <= 90.0) {
    pulso = p0 + (p90 - p0) * angulo / 90.0;
  } else {
    pulso = p90 + (p180 - p90) * (angulo - 90.0) / 90.0;
  }

  return round(pulso);
}

void setup() {

  Serial.begin(115200);

  servo1.setPeriodHertz(50);
  servo2.setPeriodHertz(50);

  servo1.attach(PIN_SERVO1, 580, 2500);
  servo2.attach(PIN_SERVO2, 570, 2500);

  // Posicion inicial de ambos servos: 90 grados
  servo1.writeMicroseconds(PWM1_90);
  servo2.writeMicroseconds(PWM2_90);

  Serial.println("CONTROL DE DOS SERVOMOTORES");
  Serial.println("Ingrese los dos angulos separados por un espacio.");
  Serial.println("Ejemplo: 45 120");
}

void loop() {

  if (Serial.available() > 0) {

    String entrada = Serial.readStringUntil('\n');
    entrada.trim();

    float angulo1, angulo2;
    char extra;

    if (sscanf(entrada.c_str(), "%f %f %c",
               &angulo1, &angulo2, &extra) == 2
        && angulo1 >= 0 && angulo1 <= 180
        && angulo2 >= 0 && angulo2 <= 180) {

      int pwm1 = anguloAPWM(
        angulo1, PWM1_0, PWM1_90, PWM1_180
      );

      int pwm2 = anguloAPWM(
        angulo2, PWM2_0, PWM2_90, PWM2_180
      );

      // Enviar las dos posiciones
      servo1.writeMicroseconds(pwm1);
      servo2.writeMicroseconds(pwm2);

      // Mostrar resultados en una sola linea
      Serial.print("Servo 1: ");
      Serial.print(angulo1, 2);
      Serial.print(" grados (");
      Serial.print(pwm1);
      Serial.print(" us) | Servo 2: ");
      Serial.print(angulo2, 2);
      Serial.print(" grados (");
      Serial.print(pwm2);
      Serial.println(" us)");

    } else {

      Serial.println("ERROR: Ingrese dos angulos entre 0 y 180.");
      Serial.println("Ejemplo: 45 120");
    }
  }
}