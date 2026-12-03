// =====================================================================
// config.h — GENERADO AUTOMÁTICAMENTE. NO EDITAR A MANO.
// Fuente: config/robot_params.json  (huella sha256 6368fc04ff8d)
// Regenerar: python3 04_modelado/scripts/generar_config_h.py
// =====================================================================
#pragma once

// ---- Geometría [mm] -------------------------------------------------
constexpr float L1_MM = 100.0f;
constexpr float L2_MM = 100.0f;

// ---- Articulaciones y discretización [grados] ------------------------
constexpr int DQ_DEG = 5;
constexpr int Q1_MIN = 0;
constexpr int Q1_MAX = 180;
constexpr int Q2_MIN = 0;
constexpr int Q2_MAX = 150;
constexpr int Q1_INICIAL = 90;
constexpr int Q2_INICIAL = 150;
constexpr int N1 = (Q1_MAX - Q1_MIN) / DQ_DEG + 1;   // 37
constexpr int N2 = (Q2_MAX - Q2_MIN) / DQ_DEG + 1;   // 31
constexpr int N_ESTADOS = N1 * N2;                    // 1147

// ---- Acciones: {articulación (0 = hombro, 1 = codo), delta en grados} -
constexpr int N_ACCIONES = 4;
constexpr int ACCION_EJE[N_ACCIONES]   = {0, 0, 1, 1};
constexpr int ACCION_DELTA[N_ACCIONES] = {5, -5, 5, -5};

// ---- Objetivos [mm], origen en el eje del hombro ----------------------
constexpr int N_OBJETIVOS = 4;
constexpr const char* OBJETIVO_NOMBRE[N_OBJETIVOS] = {"P1", "P2", "P3", "P4"};
constexpr float OBJETIVO_X[N_OBJETIVOS] = {-120.0f, 0.0f, 120.0f, 0.0f};
constexpr float OBJETIVO_Y[N_OBJETIVOS] = {120.0f, 180.0f, 120.0f, 100.0f};

// ---- MDP y recompensas -----------------------------------------------
constexpr float GAMMA = 0.95f;
constexpr float ALPHA = 0.3f;
constexpr int MAX_PASOS = 150;
constexpr float TOLERANCIA_MM = 5.0f;
constexpr float R_PASO = -1.0f;
constexpr float R_META = 100.0f;
constexpr float R_LIMITE = -5.0f;
constexpr float ESCALA_PHI_MM = 10.0f;
constexpr bool USAR_APROXIMACION = true;

// ---- Exploración epsilon-greedy (05_simulacion/config/base.json) -------
constexpr float EPS0 = 1.0f;
constexpr float EPS_MIN = 0.05f;
constexpr float EPS_DECAIMIENTO = 0.98f;

// ---- Hardware (03_electronica/README.md) ------------------------------
constexpr int PIN_SERVO_HOMBRO = 18;
constexpr int PIN_SERVO_CODO = 19;
constexpr int PIN_LDR = 34;
constexpr int PIN_LED_BOTON = 25;
// Calibración de los servos (D-14): pulso [us] para 0°, 90° y 180° del servo; lineal por tramos
constexpr int PULSOS_HOMBRO_US[3] = {2500, 1610, 580};
constexpr int PULSOS_CODO_US[3] = {2500, 1580, 570};
constexpr int OFFSET_HOMBRO_DEG = 0;
constexpr int OFFSET_CODO_DEG = 0;
constexpr bool INVERTIR_CODO = false;
constexpr int TIEMPO_ASENTAMIENTO_MS = 150;
constexpr int LDR_MUESTRAS = 8;
constexpr int LDR_ESPERA_LED_MS = 15;
constexpr int LDR_UMBRAL_DELTA = 400;
// Modo de éxito en el robot: 0 = solo cinemática directa, 1 = solo LDR, 2 = LDR y cinemática directa
constexpr int MODO_EXITO = 1;
constexpr int GUARDAR_CADA_EPISODIOS = 10;

#define CONFIG_HUELLA "6368fc04ff8d"
