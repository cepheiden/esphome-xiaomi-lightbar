// SPDX-License-Identifier: GPL-3.0-or-later
// Xiaomi MJGJD01YL. On-air format documented by lamperez/xiaomi-lightbar-nrf24.
#include "lamp.h"
#include <math.h>
#include <string.h>

static void encode(uint8_t *frame, const uint8_t id[3], uint8_t seq, uint8_t op, int steps)
{
    static const uint8_t header[8] = {0x53,0x39,0x14,0xdd,0x1c,0x49,0x34,0x12};
    memcpy(frame, header, 8);
    memcpy(frame+8, id, 3);
    frame[11] = 0xff;
    frame[12] = seq;
    frame[13] = op;
    frame[14] = (uint8_t)steps;
    uint16_t crc = 0xfffe;
    for (int i=0; i<15; ++i) {
        crc ^= frame[i] << 8;
        for (int j=0; j<8; ++j)
            crc = (crc << 1) ^ ((crc & 0x8000) ? 0x1021 : 0);
    }
    frame[15] = crc >> 8;
    frame[16] = (uint8_t)crc;
}

bool lamp_frame(uint8_t *frame, const uint8_t id[3], uint8_t seq, char action, int steps)
{
    uint8_t op;
    switch (action) {
        case 'L': op = steps > 0 ? 4 : 5; break;
        case 'T': op = steps > 0 ? 2 : 3; break;
        case 'P': op = 1; break;
        default: return false;
    }
    if (steps < -4 || steps > 4 || (steps == 0) != (action == 'P')) return false;
    encode(frame, id, seq, op, steps);
    return true;
}

// The physical dial has 16 positions on each axis. Round to the closest
// position and report its representable percentage or nominal kelvin value.
int lamp_level(char axis, int target)
{
    if (axis == 'L' && target >= 0 && target <= 100)
        return (target * 15 + 50) / 100;
    if (axis == 'T' && target >= 2700 && target <= 6500)
        return ((target - 2700) * 15 + 1900) / 3800;
    return -1;
}

int lamp_display(char axis, int level)
{
    if (level < 0 || level > 15) return -1;
    if (axis == 'L') return (level * 100 + 7) / 15;
    if (axis == 'T') return 2700 + ((level * 38 + 7) / 15) * 100;
    return -1;
}

// Absolute dial protocol documented by lamperez/xiaomi-lightbar-nrf24.
// The out-of-range -16 primes the low end. A second command (even zero)
// applies the level. Both use the positive opcode, each with a new counter.
bool lamp_add_target(lamp_batch_t *batch, const uint8_t id[3], uint8_t last_seq, char axis, int level)
{
    if (batch->count > LAMP_MAX_FRAMES - 2 || lamp_display(axis, level) < 0) return false;
    const uint8_t op = axis == 'L' ? 4 : 2;
    const uint8_t seq = last_seq + batch->count + 1;
    encode(batch->frames[batch->count++], id, seq, op, -16);
    encode(batch->frames[batch->count++], id, seq + 1, op, level);
    return true;
}

// Three offsets cover four frequencies with the matching local oscillators.
// Frequency offsets measured relative to this pair of S3 boards.
enum { SPS = LAMP_RATE/2000000, TRAIN = 5, BITS = 8*(LAMP_FRAME+TRAIN),
       LENGTH = BITS*SPS, RAMP = 2*SPS, OFFSET = 320 };
_Static_assert(LENGTH+RAMP+OFFSET < LAMP_SAMPLES && LAMP_SAMPLES % 256 == 0, "IQ length");

static void packet_iq(uint32_t *buffer, const uint8_t *frame, float offset_hz)
{
    const float pi = 3.14159265358979323846f;
    float phase = 0;
    float weight[SPS];
    for (int k=0; k<SPS; ++k)
        weight[k] = 0.5f + 0.5f*erff(3.50f*((k+0.5f)/SPS - 0.5f));
    float prev = 1;
    for (int bit=0; bit<BITS; ++bit) {
        uint8_t byte = bit/8 < TRAIN ? 0x55 : frame[bit/8-TRAIN];
        float sign = byte & (0x80 >> (bit%8)) ? 1 : -1;
        for (int k=0; k<SPS; ++k) {
            int n = bit*SPS+k;
            float shaped = prev + (sign-prev)*weight[k];
            phase += (2*pi/LAMP_RATE)*(offset_hz+505000.0f*shaped);
            if (phase > pi) phase -= 2*pi;
            if (phase < -pi) phase += 2*pi;
            float amplitude = 64;
            if (n<RAMP) amplitude *= 0.5f-0.5f*cosf(pi*n/RAMP);
            int32_t i = lroundf(amplitude*cosf(phase));
            int32_t q = lroundf(amplitude*sinf(phase));
            buffer[n] = ((uint32_t)i & 1023u) | (((uint32_t)q & 1023u) << 10);
        }
        prev = sign;
    }
    for (int k=0; k<RAMP; k++) {
        phase += (2*pi/LAMP_RATE)*(offset_hz+505000.0f*prev);
        float a = 32*(1+cosf(pi*(k+1)/RAMP));
        int32_t i = lroundf(a*cosf(phase)), q = lroundf(a*sinf(phase));
        buffer[LENGTH+k] = ((uint32_t)i & 1023u) | (((uint32_t)q & 1023u) << 10);
    }
}

void lamp_iq(uint32_t *buffer, const uint8_t frame[LAMP_FRAME])
{
    memset(buffer, 0, LAMP_VARIANTS*LAMP_SAMPLES*sizeof(*buffer));
    // LO 2412 MHz for 2406 and 2415, then LO 2437/2462 for 2443/2468.
    // The remote measured ~85 kHz below nominal relative to the receiver.
    packet_iq(buffer+OFFSET, frame, -6090000.0f);
    packet_iq(buffer+OFFSET+LAMP_SAMPLES, frame, 2910000.0f);
    packet_iq(buffer+OFFSET+2*LAMP_SAMPLES, frame, 5910000.0f);
}
