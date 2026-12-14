#pragma once

// Habilitar solo entradas ya conectadas y comprobadas.
// Orden ruedas DI, TI, DD, TD. Orden potenciómetros q1, q2, q3, q4.
constexpr uint8_t ENCODERS_CONECTADOS = 0b0000;
constexpr uint8_t POTS_CONECTADOS = 0b0000;
constexpr bool BAT_CONECTADA = false;
constexpr bool PE_CONECTADA = false;
constexpr bool PROBAR_IMU = true;
