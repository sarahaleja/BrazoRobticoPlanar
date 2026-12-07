#include <ESP32Servo.h>
#include <math.h>
Servo servo1, servo2;
const int PIN_SERVO1=18, PIN_SERVO2=19, PIN_LDR=34;
const int S1_0=2420, S1_90=1420, S1_171=500;
const int S2_0=2390, S2_90=1420, S2_180=570;
const float S1_MIN=5, S1_MAX=165, S2_MIN=5, S2_MAX=175;
const float INICIO[2]={90,90}, P1[2]={76.95,26.10}, P2[2]={113,45}, P3[2]={108,163};
float angulo1=90, angulo2=90;
const int NUM_MUESTRAS=20, ADC_MAX=4095, TIEMPO_ESPERA=1000;
int pulsoServo1(float angulo){
  if(angulo<=90) return round(S1_0+(S1_90-S1_0)*angulo/90.0);
  return round(S1_90+(S1_171-S1_90)*(angulo-90.0)/81.0);
}
int pulsoServo2(float angulo){
  if(angulo<=90) return round(S2_0+(S2_90-S2_0)*angulo/90.0);
  return round(S2_90+(S2_180-S2_90)*(angulo-90.0)/90.0);
}
float leerLDR(){
  float suma=0;
  for(int i=0;i<NUM_MUESTRAS;i++){suma+=analogRead(PIN_LDR);delay(5);}
  return suma/NUM_MUESTRAS;
}
void mostrarResultados(){
  float adc=leerLDR();
  float porcentaje=100.0*adc/ADC_MAX;
  Serial.print("Servo 1: ");Serial.print(angulo1,2);
  Serial.print(" grados (");Serial.print(pulsoServo1(angulo1));Serial.print(" us)");
  Serial.print(" | Servo 2: ");Serial.print(angulo2,2);
  Serial.print(" grados (");Serial.print(pulsoServo2(angulo2));Serial.print(" us)");
  Serial.print(" | ADC: ");Serial.print(adc,2);
  Serial.print(" | Luz relativa: ");Serial.print(porcentaje,2);Serial.println(" %");
}
void moverServos(float a1,float a2){
  if(!isfinite(a1)||!isfinite(a2)||a1<S1_MIN||a1>S1_MAX||a2<S2_MIN||a2>S2_MAX){
    Serial.println("Error: angulos fuera del rango operativo.");return;
  }
  servo1.writeMicroseconds(pulsoServo1(a1));
  servo2.writeMicroseconds(pulsoServo2(a2));
  angulo1=a1;angulo2=a2;
  delay(TIEMPO_ESPERA);mostrarResultados();
}
void setup(){
  Serial.begin(115200);
  servo1.setPeriodHertz(50);servo2.setPeriodHertz(50);
  servo1.attach(PIN_SERVO1,S1_171,S1_0);servo2.attach(PIN_SERVO2,S2_180,S2_0);
  pinMode(PIN_LDR,INPUT);analogReadResolution(12);
  analogSetPinAttenuation(PIN_LDR,ADC_11db);
  delay(500);
  moverServos(INICIO[0],INICIO[1]);
}
void loop(){
  if(Serial.available()>0){
    String entrada=Serial.readStringUntil('\n');entrada.trim();entrada.toUpperCase();
    if(entrada=="P1"){Serial.println("Objetivo P1");moverServos(P1[0],P1[1]);return;}
    if(entrada=="P2"){Serial.println("Objetivo P2");moverServos(P2[0],P2[1]);return;}
    if(entrada=="P3"){Serial.println("Objetivo P3");moverServos(P3[0],P3[1]);return;}
    if(entrada=="C"){Serial.println("Posicion inicial");moverServos(INICIO[0],INICIO[1]);return;}
    if(entrada=="L"){mostrarResultados();return;}
    float a1,a2;char extra;
    int datos=sscanf(entrada.c_str(),"%f %f %c",&a1,&a2,&extra);
    if(datos==2){moverServos(a1,a2);}else{Serial.println("Comando no reconocido.");}
  }
}
