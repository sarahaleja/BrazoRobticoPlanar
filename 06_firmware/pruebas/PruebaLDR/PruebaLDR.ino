const int PIN_LDR=34;
void setup(){Serial.begin(115200);pinMode(PIN_LDR,INPUT);analogReadResolution(12);analogSetPinAttenuation(PIN_LDR,ADC_11db);}
void loop(){float a=0,v=0;for(int i=0;i<20;i++){a+=analogRead(PIN_LDR);v+=analogReadMilliVolts(PIN_LDR);delay(5);}a/=20;v/=20;Serial.printf("ADC: %.2f | mV: %.2f | Luz relativa: %.2f %%\n",a,v,100*a/4095);delay(300);}
