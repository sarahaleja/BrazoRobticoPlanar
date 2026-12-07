#include <ESP32Servo.h>
Servo s1,s2;int p1=1420,p2=1420;
void setup(){Serial.begin(115200);s1.setPeriodHertz(50);s2.setPeriodHertz(50);s1.attach(18,500,2420);s2.attach(19,570,2390);s1.writeMicroseconds(p1);s2.writeMicroseconds(p2);}
void loop(){if(!Serial.available())return;String c=Serial.readStringUntil('\n');c.trim();c.toUpperCase();int a=p1,b=p2;char e;
if(c=="1+")a+=10;else if(c=="1-")a-=10;else if(c=="2+")b+=10;else if(c=="2-")b-=10;else if(c=="C")a=b=1420;else if(c!="P"&&sscanf(c.c_str(),"%d %d %c",&a,&b,&e)!=2)return;
if(a<500||a>2420||b<570||b>2390){Serial.println("Fuera de rango");return;}p1=a;p2=b;s1.writeMicroseconds(a);s2.writeMicroseconds(b);Serial.printf("%d %d\n",a,b);}
