// SPDX-License-Identifier: MIT
// Latched fault states of the CONVEY host. REFERENCE FIRMWARE: compiles, NOT tested on hardware.
// Every one of them ends acquisition, switches the bias amplifier off, powers the ADS1299 down
// and returns the J1 signals to their safe state. Only a host reset leaves a fault.
#pragma once
#include <Arduino.h>

enum Fault : uint8_t { F_NONE = 0, F_ISO_UNPOWERED, F_ADS_ID, F_CONFIG, F_DRDY_LOST, F_BAD_DATA, F_IMU_LOCK };

inline const char* fault_text(Fault f) {
  switch (f) {
    case F_ISO_UNPOWERED: return "isolated side unpowered (nDRDY and MISO both stuck low)";
    case F_ADS_ID:        return "ADS1299 did not identify";
    case F_CONFIG:        return "register write failed a safety check";
    case F_DRDY_LOST:     return "DRDY stopped";
    case F_BAD_DATA:      return "ADS1299 frames unreadable (status word wrong)";
    case F_IMU_LOCK:      return "IMU I2C interface could not be confirmed off";
    default:              return "none";
  }
}
