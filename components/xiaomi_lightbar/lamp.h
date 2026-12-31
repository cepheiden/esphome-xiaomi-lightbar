// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

enum { LAMP_FRAME = 17, LAMP_SAMPLES = 4608, LAMP_VARIANTS = 3, LAMP_RATE = 40000000 };
enum { LAMP_MAX_FRAMES = 5 }; // Two targets plus at most one button press.
typedef struct {
    uint8_t frames[LAMP_MAX_FRAMES][LAMP_FRAME];
    uint8_t count;
} lamp_batch_t;

bool lamp_frame(uint8_t *frame, const uint8_t id[3], uint8_t seq, char action, int steps);
int lamp_level(char axis, int target);
int lamp_display(char axis, int level);
bool lamp_add_target(lamp_batch_t *batch, const uint8_t id[3], uint8_t last_seq, char axis, int level);
void lamp_iq(uint32_t *buffer, const uint8_t frame[LAMP_FRAME]);

#ifdef __cplusplus
}
#endif
