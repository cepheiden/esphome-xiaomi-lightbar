// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <stdbool.h>
#include <stdint.h>

enum { LAMP_FRAME = 17, LAMP_SAMPLES = 4608, LAMP_VARIANTS = 3, LAMP_RATE = 40000000 };
bool lamp_frame(uint8_t *frame, const uint8_t id[3], uint8_t seq, char action, int steps);
void lamp_iq(uint32_t *buffer, const uint8_t frame[LAMP_FRAME]);
