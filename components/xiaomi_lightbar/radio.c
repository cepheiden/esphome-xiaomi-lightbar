// SPDX-License-Identifier: GPL-3.0-or-later
#include "radio.h"
#include "esp_rom_sys.h"
#include "esp_timer.h"
#include "esp_system.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "iq_tx.h"
#include "lamp.h"

static uint32_t samples[LAMP_VARIANTS*LAMP_SAMPLES];
static esp_timer_handle_t guard;

static void emergency_stop(void *unused) { esp_restart(); }

static bool transmit_frame(const uint8_t frame[LAMP_FRAME])
{
    lamp_iq(samples, frame);
    // Identical packet/counter, one copy per channel per round. Each data
    // burst ends after 97 us. The 115.2 us buffer has silence on both ends.
    static const unsigned lo[] = {1,1,6,11}, variant[] = {0,1,2,2};
    int64_t first = esp_timer_get_time(), next = first;
    for (unsigned burst=0; burst<40; ++burst) {
        const unsigned slot = burst%4;
        ESP_ERROR_CHECK(iq_tx_lamp_lo(lo[slot]));
        if (slot != 3)
            ESP_ERROR_CHECK(iq_tx_load(samples+variant[slot]*LAMP_SAMPLES, LAMP_SAMPLES));
        int64_t wait = next - esp_timer_get_time();
        if (wait>0) esp_rom_delay_us(wait);
        next = esp_timer_get_time()+326;
        ESP_ERROR_CHECK(esp_timer_start_once(guard, 30000));
        esp_err_t started = iq_tx_start_loop();
        iq_tx_status_t on = iq_tx_status();
        if (started == ESP_OK) esp_rom_delay_us(99);
        ESP_ERROR_CHECK(iq_tx_stop());
        ESP_ERROR_CHECK(esp_timer_stop(guard));
        iq_tx_status_t off = iq_tx_status();
        if (off.running || off.playback_register) esp_restart();
        if (started != ESP_OK || !on.running || !(on.playback_register & (1u<<31))) return false;
        if (esp_timer_get_time()-first > 100000) return false;
    }
    return true;
}

bool lightbar_transmit(const lamp_batch_t *batch)
{
    if (!batch->count || batch->count > LAMP_MAX_FRAMES) return false;
    const esp_timer_create_args_t alarm = {.callback=emergency_stop, .name="rf_guard"};
    if (esp_timer_create(&alarm, &guard) != ESP_OK) return false;
    const iq_tx_config_t cfg = {.channel=1, .rf_backoff_qdb=108};
    if (iq_tx_init(&cfg) != ESP_OK || iq_tx_set_sample_rate(LAMP_RATE) != ESP_OK)
        return false;
    for (unsigned i = 0; i < batch->count; ++i) {
        // The radio is stopped between bursts. Keep Wi-Fi down until all
        // frames are complete and never replay a partial batch on boot.
        if (i) vTaskDelay(pdMS_TO_TICKS(24));
        if (!transmit_frame(batch->frames[i])) return false;
    }
    return true;
}
