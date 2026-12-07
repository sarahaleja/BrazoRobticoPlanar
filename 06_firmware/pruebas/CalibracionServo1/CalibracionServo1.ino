#include <ESP32Servo.h>
Servo s;
const int PIN=18, MIN_US=500, MAX_US=2420;
int pulso=1420;
void setup(){Serial.begin(115200);s.setPeriodHertz(50);s.attach(PIN,MIN_US,MAX_US);s.writeMicroseconds(pulso);}
void loop(){if(!Serial.available())return;String c=Serial.readStringUntil('\n');c.trim();c.toUpperCase();int p=pulso;
if(c=="+")p+=5;else if(c=="-")p-=5;else if(c=="C")p=1420;else if(c!="P"){char e;if(sscanf(c.c_str(),"%d %c",&p,&e)!=1)return;}
if(p<MIN_US||p>MAX_US){Serial.println("Fuera de rango");return;}pulso=p;s.writeMicroseconds(pulso);Serial.println(pulso);}
