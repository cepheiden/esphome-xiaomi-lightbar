/* SPDX-License-Identifier: GPL-3.0-or-later
 * Extracted from the verified S3 iq_sdr_prepare_tx / rf_timing_probe path.
 * Preserve vendor RF bring-up; the three explicit NCO clears are essential.
 */
#include "backend.h"
#include "esp_check.h"
#include "esp_phy_cert_test.h"
#include "esp_phy_init.h"
#include "esp_private/periph_ctrl.h"
#include "esp_rom_sys.h"
#include "esp_wifi.h"
#include "heap_memory_layout.h"
#include "soc/periph_defs.h"
#include "soc/soc.h"

#define SRAM_BASE 0x3fcd0000u
#define SRAM_END 0x3fce0000u
#define OWNER 0x600c101cu
#define ADC 0x60033d5cu
#define PLAY 0x60033d64u
SOC_RESERVE_MEMORY_REGION(SRAM_BASE, SRAM_END, iq_tx_s3_sram);

extern void rom_pbus_debugmode(void), rom_pbus_workmode(void);
extern void rom_pbus_xpd_tx_on(unsigned, unsigned), rom_pbus_xpd_tx_off(void);
extern void rom_pbus_xpd_rx_off(void);
extern void rom_set_txclk_en(unsigned), rom_set_rxclk_en(unsigned), rom_dac_rate_set(unsigned);
extern void rom_loopback_mode_en(unsigned), rom_set_loopback_gain(unsigned, unsigned, unsigned);
extern void force_txon_mode(unsigned, unsigned, unsigned), stop_tx_tone(unsigned);
extern void set_chanfreq(unsigned, unsigned);

static iq_tx_config_t settings;
static uint32_t owner_idle;
static const uint32_t rates[] = {40000000, 80000000};
static iq_tx_caps_t caps = {"ESP32-S3", 40000000, 16128, 256, false, rates, 2};
static inline void fence(void)
{
    __asm__ volatile("memw" ::: "memory");
}
const iq_tx_caps_t *iq_backend_caps(void)
{
    return &caps;
}
void iq_backend_set_rate(uint32_t sample_rate_hz)
{
    caps.sample_rate_hz = sample_rate_hz;
}

esp_err_t iq_backend_stop(void)
{
    REG_WRITE(PLAY, 0);
    REG_WRITE(ADC, 0);
    stop_tx_tone(0);
    force_txon_mode(0, 0, 0);
    rom_loopback_mode_en(0);
    rom_pbus_xpd_tx_off();
    rom_pbus_xpd_rx_off();
    rom_set_txclk_en(0);
    rom_set_rxclk_en(0);
    rom_pbus_workmode();
    REG_WRITE(OWNER, owner_idle);
    fence();
    return ESP_OK;
}

esp_err_t iq_backend_init(const iq_tx_config_t *config)
{
    settings = *config;
    // Local change: ESPHome already started Wi-Fi and drained its connections.
    // Finish releasing the driver before reserving the PHY exclusively.
    ESP_RETURN_ON_ERROR(esp_wifi_stop(), "iq_tx", "stop");
    ESP_RETURN_ON_ERROR(esp_wifi_deinit(), "iq_tx", "deinit");
    esp_wifi_power_domain_on();
    periph_module_enable(PERIPH_WIFI_MODULE);
    esp_phy_enable(PHY_MODEM_WIFI);
    esp_phy_rftest_config(1);
    esp_phy_rftest_init();
    esp_phy_tx_contin_en(false);
    esp_phy_cbw40m_en(false);
    owner_idle = REG_READ(OWNER) & ~15u;
    return iq_backend_stop();
}

esp_err_t iq_backend_load(const uint32_t *samples, size_t count)
{
    REG_WRITE(OWNER, owner_idle);
    volatile uint32_t *dest = (volatile uint32_t *)SRAM_BASE;
    for (size_t n = 0; n < count; ++n) {
        dest[n] = samples[n];
    }
    fence();
    return ESP_OK;
}

// Local change for the lamp. The next start applies this setting before playback.
esp_err_t iq_tx_lamp_lo(unsigned channel)
{
    if (channel != 1 && channel != 6 && channel != 11) return ESP_ERR_INVALID_ARG;
    if (!settings.channel || iq_tx_status().running) return ESP_ERR_INVALID_STATE;
    settings.channel = channel;
    return ESP_OK;
}

esp_err_t iq_backend_start(size_t count, uint32_t period_us)
{
    if (period_us) {
        return ESP_ERR_NOT_SUPPORTED;
    }
    unsigned dac_clock = caps.sample_rate_hz == 40000000 ? 1 : 0;
    set_chanfreq(2412 + 5 * (settings.channel - 1), 0);
    stop_tx_tone(0);
    rom_pbus_debugmode();
    rom_set_txclk_en(1);
    rom_dac_rate_set(dac_clock);
    rom_pbus_xpd_tx_on(0, 128);
    rom_set_rxclk_en(1);
    rom_set_loopback_gain(0, 0x104, 128);
    rom_loopback_mode_en(1);
    force_txon_mode(1, 0, 10);
    esp_rom_delay_us(20);
    rom_loopback_mode_en(0);
    esp_phy_wifi_tx_tone(1, settings.channel, settings.rf_backoff_qdb);
    rom_set_txclk_en(1);
    rom_set_rxclk_en(0);
    rom_dac_rate_set(dac_clock);
    REG_CLR_BIT(0x60006040, BIT(18));
    REG_CLR_BIT(0x60006044, BIT(18));
    REG_CLR_BIT(0x6000604c, BIT(18));
    REG_WRITE(ADC, 0);
    REG_WRITE(PLAY, 0);
    REG_WRITE(OWNER, owner_idle | 4u);
    uint32_t control = (uint32_t)count | (((uint32_t)count & 255u) << 20) | BIT(19);
    if (!dac_clock) {
        control |= BIT(15);
    }
    REG_WRITE(PLAY, control);
    fence();
    REG_WRITE(PLAY, control | BIT(31));
    fence();
    return ESP_OK;
}
uint32_t iq_backend_playback_register(void)
{
    return REG_READ(PLAY);
}
