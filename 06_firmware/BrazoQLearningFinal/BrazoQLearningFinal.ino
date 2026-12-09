
#include <Arduino.h>
#include <ESP32Servo.h>
#include <math.h>
#include <esp_system.h>
#include "tablas_q.h"

struct Transicion {

    float recompensa;
    bool terminal;
    bool invalida;
    bool interrumpida;
};


Transicion ejecutarAccion(int accion);

// ============================================================
// 1. CONFIGURACION DEL HARDWARE
// ============================================================

constexpr int PIN_SERVO1 = 18;
constexpr int PIN_SERVO2 = 19;
constexpr int PIN_LDR = 34;

constexpr int ADC_MAX = 4095;
constexpr int MUESTRAS_ADC = 20;
constexpr int INTERVALO_ADC_MS = 5;
constexpr int ESTABILIZACION_MS = 1000;

Servo servo1;
Servo servo2;

// ============================================================
// 2. CONFIGURACION DEL MDP
// ============================================================

constexpr int MIN_S1 = 5;
constexpr int MAX_S1 = 165;

constexpr int MIN_S2 = 5;
constexpr int MAX_S2 = 175;

constexpr int DELTA = 5;

constexpr int N_S1 = 33;
constexpr int N_S2 = 35;
constexpr int N_ACCIONES = 8;

constexpr int INICIO_S1 = 90;
constexpr int INICIO_S2 = 90;

constexpr float L1 = 100.0f;
constexpr float L2 = 100.0f;

constexpr float ALPHA = 0.1f;
constexpr float GAMMA = 0.99f;
constexpr float EPSILON = 0.2f;

constexpr float COSTO_ACCION = 0.01f;
constexpr float RECOMPENSA_META = 1.0f;
constexpr float PENALIZACION_LIMITE = -1.0f;

constexpr float PESO_DISTANCIA = 1.0f;
constexpr float PESO_LDR = 1.0f;

// Tolerancia geometrica preliminar para evitar
// falsos positivos opticos lejos del objetivo.
constexpr float TOLERANCIA_MM = 30.0f;

constexpr int MAX_PASOS = 100;

// ============================================================
// 3. OBJETIVOS
// ============================================================

struct Objetivo {
    const char* nombre;
    float x;
    float y;
    float umbral;
};

Objetivo objetivos[3] = {
    {"P1", -120.0f, 120.0f, 4000.0f},
    {"P2",    0.0f, 180.0f, 3700.0f},
    {"P3",  120.0f, 120.0f, 4000.0f}
};

int objetivoActual = 0;

// ============================================================
// 4. ACCIONES
// ============================================================

const int acciones[N_ACCIONES][2] = {
    {  5,   0},
    { -5,   0},
    {  0,   5},
    {  0,  -5},
    { 15,   0},
    {-15,   0},
    {  0,  15},
    {  0, -15}
};

// ============================================================
// 5. TABLA Q EN SRAM
// ============================================================

static float Q[N_S1][N_S2][N_ACCIONES] = {};

int beta1 = INICIO_S1;
int beta2 = INICIO_S2;

float adcActual = 0.0f;

bool detener = false;
bool movimientoHabilitado = false;

// ============================================================
// 6. CALIBRACION DE SERVOMOTORES
// ============================================================

int pulsoServo1(float angulo) {

    float pulso;

    if (angulo <= 90.0f) {

        pulso = 2420.0f
              - 1000.0f * angulo / 90.0f;

    } else {

        pulso = 1420.0f
              - 920.0f * (angulo - 90.0f) / 81.0f;
    }

    return lroundf(pulso);
}

int pulsoServo2(float angulo) {

    float pulso;

    if (angulo <= 90.0f) {

        pulso = 2390.0f
              - 970.0f * angulo / 90.0f;

    } else {

        pulso = 1420.0f
              - 850.0f * (angulo - 90.0f) / 90.0f;
    }

    return lroundf(pulso);
}

// ============================================================
// 7. ADQUISICION DEL LDR
// ============================================================

float leerLDR() {

    uint32_t suma = 0;

    for (int i = 0; i < MUESTRAS_ADC; i++) {

        suma += analogRead(PIN_LDR);

        delay(INTERVALO_ADC_MS);
    }

    return (float)suma / MUESTRAS_ADC;
}

// ============================================================
// 8. CONTROL Y SEGURIDAD
// ============================================================

bool angulosValidos(int b1, int b2) {

    return (
        b1 >= MIN_S1 &&
        b1 <= MAX_S1 &&
        b2 >= MIN_S2 &&
        b2 <= MAX_S2
    );
}

bool perteneceMalla(int b1, int b2) {

    return angulosValidos(b1, b2)
        && (b1 - MIN_S1) % DELTA == 0
        && (b2 - MIN_S2) % DELTA == 0;
}

void revisarParada() {

    if (Serial.available()) {

        if (Serial.peek() == '!') {

            Serial.read();

            detener = true;
            movimientoHabilitado = false;

            Serial.println("STOP");
        }
    }
}

bool moverRobot(int nuevo1, int nuevo2) {

    if (!movimientoHabilitado || detener) {
        return false;
    }

    if (!angulosValidos(nuevo1, nuevo2)) {
        return false;
    }

    // Movimiento incremental para evitar saltos bruscos.

    int diferencia1 = nuevo1 - beta1;
    int diferencia2 = nuevo2 - beta2;

    int pasos = max(
        abs(diferencia1),
        abs(diferencia2)
    );

    for (int i = 1; i <= pasos; i++) {

        revisarParada();

        if (detener) {
            return false;
        }

        float fraccion = (float)i / pasos;

        float b1 = beta1 + diferencia1 * fraccion;
        float b2 = beta2 + diferencia2 * fraccion;

        servo1.writeMicroseconds(pulsoServo1(b1));
        servo2.writeMicroseconds(pulsoServo2(b2));

        delay(20);
    }

    beta1 = nuevo1;
    beta2 = nuevo2;

    unsigned long inicio = millis();

    while (millis() - inicio < ESTABILIZACION_MS) {

        revisarParada();

        if (detener) {
            return false;
        }

        delay(10);
    }

    adcActual = leerLDR();

    return true;
}

// ============================================================
// 9. CINEMATICA DIRECTA
// ============================================================

void cinematicaDirecta(
    int b1,
    int b2,
    float &x,
    float &y
) {

    float theta1 = (180.0f - b1) * DEG_TO_RAD;
    float theta2 = (90.0f - b2) * DEG_TO_RAD;

    x = L1 * cosf(theta1)
      + L2 * cosf(theta1 + theta2);

    y = L1 * sinf(theta1)
      + L2 * sinf(theta1 + theta2);
}

float distanciaObjetivo(int b1, int b2) {

    float x, y;

    cinematicaDirecta(b1, b2, x, y);

    float dx = x - objetivos[objetivoActual].x;
    float dy = y - objetivos[objetivoActual].y;

    return sqrtf(dx * dx + dy * dy);
}

// ============================================================
// 10. ESTADOS Y TERMINACION
// ============================================================

int indiceS1(int angulo) {
    return (angulo - MIN_S1) / DELTA;
}

int indiceS2(int angulo) {
    return (angulo - MIN_S2) / DELTA;
}

bool objetivoAlcanzado() {

    bool deteccionOptica =
        adcActual >= objetivos[objetivoActual].umbral;

    bool proximidadGeometrica =
        distanciaObjetivo(beta1, beta2)
        <= TOLERANCIA_MM;

    return deteccionOptica && proximidadGeometrica;
}

// ============================================================
// 11. POLITICA EPSILON-GREEDY
// ============================================================

float aleatorio01() {

    return (float)(esp_random() >> 8)
           / 16777216.0f;
}

int accionGreedy(int i, int j) {

    float maximo = Q[i][j][0];

    int candidatas[N_ACCIONES];
    int cantidad = 0;

    for (int a = 0; a < N_ACCIONES; a++) {

        if (Q[i][j][a] > maximo) {
            maximo = Q[i][j][a];
        }
    }

    for (int a = 0; a < N_ACCIONES; a++) {

        if (fabsf(Q[i][j][a] - maximo) < 1e-7f) {

            candidatas[cantidad++] = a;
        }
    }

    return candidatas[esp_random() % cantidad];
}

int seleccionarAccion(int i, int j) {

    if (aleatorio01() < EPSILON) {

        return esp_random() % N_ACCIONES;
    }

    return accionGreedy(i, j);
}

float maximoQ(int i, int j) {

    float maximo = Q[i][j][0];

    for (int a = 1; a < N_ACCIONES; a++) {

        if (Q[i][j][a] > maximo) {
            maximo = Q[i][j][a];
        }
    }

    return maximo;
}

// ============================================================
// 12. TRANSICION Y RECOMPENSA
// ============================================================

Transicion ejecutarAccion(int accion) {

    int nuevo1 = beta1 + acciones[accion][0];
    int nuevo2 = beta2 + acciones[accion][1];

    if (!perteneceMalla(nuevo1, nuevo2)) {

        return {
            PENALIZACION_LIMITE,
            false,
            true,
            false
        };
    }

    float adcAnterior = adcActual;

    float distanciaAnterior =
        distanciaObjetivo(beta1, beta2);

    if (!moverRobot(nuevo1, nuevo2)) {

        return {0.0f, false, false, true};
    }

    float distanciaNueva =
        distanciaObjetivo(beta1, beta2);

    float recompensaDistancia =
        (distanciaAnterior - distanciaNueva)
        / 400.0f;

    float recompensaOptica =
        (adcActual - adcAnterior) / ADC_MAX;

    float recompensa =
        PESO_DISTANCIA * recompensaDistancia
        + PESO_LDR * recompensaOptica
        - COSTO_ACCION;

    bool terminal = objetivoAlcanzado();

    if (terminal) {

        recompensa += RECOMPENSA_META;
    }

    return {
        recompensa,
        terminal,
        false,
        false
    };
}

// ============================================================
// 13. ACTUALIZACION Q-LEARNING
// ============================================================

void actualizarQ(
    int i,
    int j,
    int accion,
    float recompensa,
    bool terminal
) {

    int siguienteI = indiceS1(beta1);
    int siguienteJ = indiceS2(beta2);

    float qSiguiente = terminal
        ? 0.0f
        : maximoQ(siguienteI, siguienteJ);

    float objetivoTD =
        recompensa + GAMMA * qSiguiente;

    float errorTD =
        objetivoTD - Q[i][j][accion];

    Q[i][j][accion] += ALPHA * errorTD;
}

// ============================================================
// 14. TELEMETRIA
// ============================================================

void imprimirEstado() {

    float x, y;

    cinematicaDirecta(beta1, beta2, x, y);

    Serial.printf(
        "ESTADO,%s,%d,%d,%.2f,%.2f,%.2f,%.2f,%d\n",
        objetivos[objetivoActual].nombre,
        beta1,
        beta2,
        adcActual,
        x,
        y,
        distanciaObjetivo(beta1, beta2),
        objetivoAlcanzado()
    );
}

void imprimirPaso(
    int episodio,
    int paso,
    int accion,
    Transicion t
) {

    Serial.printf(
        "PASO,%s,%d,%d,%d,%d,%d,"
        "%.2f,%.2f,%.6f,%d,%d\n",

        objetivos[objetivoActual].nombre,
        episodio,
        paso,
        accion,
        beta1,
        beta2,
        adcActual,
        distanciaObjetivo(beta1, beta2),
        t.recompensa,
        t.terminal,
        t.invalida
    );
}

// ============================================================
// 15. EPISODIOS DE ENTRENAMIENTO
// ============================================================

void ejecutarEpisodio(
    int episodio,
    bool entrenar
) {

    if (!moverRobot(INICIO_S1, INICIO_S2)) {
        return;
    }

    float retorno = 0.0f;

    int pasos = 0;
    int invalidas = 0;

    bool exito = objetivoAlcanzado();

    unsigned long inicio = millis();

    while (
        pasos < MAX_PASOS
        && !exito
        && !detener
    ) {

        revisarParada();

        if (detener) {
            break;
        }

        int i = indiceS1(beta1);
        int j = indiceS2(beta2);

        int accion = entrenar
            ? seleccionarAccion(i, j)
            : accionGreedy(i, j);

        Transicion t = ejecutarAccion(accion);

        if (t.interrumpida) {
            break;
        }

        if (entrenar) {

            actualizarQ(
                i,
                j,
                accion,
                t.recompensa,
                t.terminal
            );
        }

        pasos++;
        retorno += t.recompensa;

        if (t.invalida) {
            invalidas++;
        }

        exito = t.terminal;

        imprimirPaso(
            episodio,
            pasos,
            accion,
            t
        );
    }

    Serial.printf(
        "EPISODIO,%s,%d,%d,%d,%.6f,"
        "%d,%d,%.2f,%lu,%d\n",

        objetivos[objetivoActual].nombre,
        episodio,
        entrenar,
        pasos,
        retorno,
        exito,
        invalidas,
        adcActual,
        millis() - inicio,
        detener
    );
}

void entrenarAgente(int episodios) {

    if (!movimientoHabilitado) {

        Serial.println("ERROR: ejecutar ARM primero");
        return;
    }

    for (int ep = 1; ep <= episodios; ep++) {

        if (detener) {
            break;
        }

        ejecutarEpisodio(ep, true);
    }

    Serial.println("FIN_ENTRENAMIENTO");
}

// ============================================================
// 16. EXPORTACION DE LA TABLA Q
// ============================================================

void exportarQ() {

    Serial.println("Q_BEGIN");

    for (int i = 0; i < N_S1; i++) {

        for (int j = 0; j < N_S2; j++) {

            Serial.printf(
                "Q,%s,%d,%d",
                objetivos[objetivoActual].nombre,
                MIN_S1 + i * DELTA,
                MIN_S2 + j * DELTA
            );

            for (int a = 0; a < N_ACCIONES; a++) {

                Serial.printf(",%.7f", Q[i][j][a]);
            }

            Serial.println();
        }
    }

    Serial.println("Q_END");
}

// ============================================================
// 17. COMANDOS
// ============================================================

void imprimirAyuda() {

    Serial.println("===== BRAZO Q-LEARNING GLOBAL =====");

    Serial.println("ARM       : habilitar movimiento");
    Serial.println("P1/P2/P3  : seleccionar objetivo");
    Serial.println("HOME      : regresar a 90,90");
    Serial.println("MOVE b1 b2: movimiento manual");
    Serial.println("READ      : lectura del LDR");
    Serial.println("TRAIN n   : entrenar n episodios");
    Serial.println("RUN P1/P2/P3 : cargar politica y ejecutar");
    Serial.println("RUN       : ejecutar politica activa");
    Serial.println("EXPORT    : exportar tabla Q");
    Serial.println("CLEAR     : reiniciar tabla Q");
    Serial.println("!         : solicitar parada");
    Serial.println("HELP      : mostrar comandos");
}

void procesarComando(String comando) {

    comando.trim();
    comando.toUpperCase();

    if (comando == "ARM") {

        detener = false;
        movimientoHabilitado = true;

        // Tras una interrupcion, restablecer
        // la referencia de comando conocida.
        servo1.writeMicroseconds(pulsoServo1(90));
        servo2.writeMicroseconds(pulsoServo2(90));

        beta1 = 90;
        beta2 = 90;

        delay(ESTABILIZACION_MS);

        adcActual = leerLDR();

        Serial.println("ARMED");
        imprimirEstado();

    } else if (
        comando == "P1" ||
        comando == "P2" ||
        comando == "P3"
    ) {

        int nuevo = comando.charAt(1) - '1';

        if (nuevo != objetivoActual) {

            objetivoActual = nuevo;

            // Una tabla activa por objetivo.
            memcpy(Q, Q_APRENDIDAS[objetivoActual], sizeof(Q));

            Serial.println("Q_LOADED");
        }

        imprimirEstado();

    } else if (comando == "HOME") {

        if (moverRobot(INICIO_S1, INICIO_S2)) {
            imprimirEstado();
        }

    } else if (comando.startsWith("MOVE ")) {

        int b1, b2;

        if (
            sscanf(
                comando.c_str(),
                "MOVE %d %d",
                &b1,
                &b2
            ) == 2
        ) {

            if (perteneceMalla(b1, b2) && moverRobot(b1, b2)) {
                imprimirEstado();
            } else {
                Serial.println("ERROR_MOVIMIENTO");
            }

        } else {

            Serial.println("ERROR_FORMATO");
        }

    } else if (comando == "READ") {

        adcActual = leerLDR();

        imprimirEstado();

    } else if (comando.startsWith("TRAIN ")) {

        int episodios =
            comando.substring(6).toInt();

        if (episodios > 0 && episodios <= 1000) {

            entrenarAgente(episodios);

        } else {

            Serial.println("ERROR_EPISODIOS");
        }

    } else if (comando == "RUN P1" || comando == "RUN P2" || comando == "RUN P3") {
        if (!movimientoHabilitado || detener) { Serial.println("ERROR_ARM"); return; }
        objetivoActual = comando.charAt(5) - '1';
        memcpy(Q, Q_APRENDIDAS[objetivoActual], sizeof(Q));
        Serial.println("Q_LOADED");
        ejecutarEpisodio(0, false);
    } else if (comando == "RUN") {

        ejecutarEpisodio(0, false);

    } else if (comando == "EXPORT") {

        exportarQ();

    } else if (comando == "CLEAR") {

        memset(Q, 0, sizeof(Q));

        Serial.println("Q_LOADED");

    } else if (comando == "!") {

        detener = true;
        movimientoHabilitado = false;

        Serial.println("STOP");

    } else if (comando == "HELP") {

        imprimirAyuda();

    } else if (comando.length() > 0) {

        Serial.println("ERROR_COMANDO");
    }
}

// ============================================================
// 18. SETUP Y LOOP
// ============================================================

void setup() {

    memcpy(Q, Q_APRENDIDAS[0], sizeof(Q));
    Serial.begin(115200);
    Serial.setTimeout(100);

    analogReadResolution(12);

    analogSetPinAttenuation(
        PIN_LDR,
        ADC_11db
    );

    servo1.setPeriodHertz(50);
    servo2.setPeriodHertz(50);

    servo1.attach(PIN_SERVO1, 500, 2500);
    servo2.attach(PIN_SERVO2, 500, 2500);

    servo1.writeMicroseconds(pulsoServo1(90));
    servo2.writeMicroseconds(pulsoServo2(90));

    delay(ESTABILIZACION_MS);

    adcActual = leerLDR();

    Serial.println("SISTEMA_LISTO");

    Serial.printf(
        "MEMORIA_Q_BYTES,%u\n",
        (unsigned int)sizeof(Q)
    );

    Serial.printf(
        "HEAP_LIBRE_BYTES,%u\n",
        (unsigned int)ESP.getFreeHeap()
    );

    imprimirAyuda();
    imprimirEstado();
}

void loop() {

    if (Serial.available()) {

        String comando =
            Serial.readStringUntil('\n');

        procesarComando(comando);
    }

    delay(10);
}