// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <stdint.h>
#include <stdbool.h>
#ifdef __cplusplus
extern "C" {
#endif
bool lightbar_transmit(const uint8_t id[3], uint8_t seq, char action, int steps);
#ifdef __cplusplus
}
#endif
