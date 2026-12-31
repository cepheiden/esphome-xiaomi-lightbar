// SPDX-License-Identifier: GPL-3.0-or-later
#include "xiaomi_lightbar.h"
#include "esphome/core/application.h"
#include "esphome/core/log.h"
#include "esp_attr.h"
#include "esp_random.h"
#include "esp_system.h"
#include "radio.h"

namespace esphome::xiaomi_lightbar {
static const char *const TAG = "xiaomi_lightbar";
// Only the last sequence and completion status survive the software reset.
// Never store a pending operation. A reboot cannot resend a power toggle.
static RTC_NOINIT_ATTR uint32_t previous;
static constexpr uint32_t MARK = 0x4C420000;

void Lightbar::setup() {
  if (esp_reset_reason() == ESP_RST_SW && (previous & 0xFFFF0000) == MARK) {
    sequence_ = previous & 0xFF;
    if (previous & 0x100) {
      ESP_LOGI(TAG, "Radio burst completed, sequence %u", sequence_);
    } else {
      ESP_LOGW(TAG, "Previous radio command did not complete");
    }
  } else {
    sequence_ = esp_random() & 0xFF;
  }
  previous = 0;
}

void Lightbar::request(char action, int steps) {
  if (busy_) return;
  busy_ = true;
  // Give the native API time to drain its response before leaving Wi-Fi.
  set_timeout(150, [this, action, steps]() {
    ESP_LOGI(TAG, "Leaving Wi-Fi for one light bar command");
    App.safe_shutdown(1000);
    uint8_t sequence = ++sequence_;
    previous = MARK | sequence;
    if (lightbar_transmit(remote_, sequence, action, steps))
      previous |= 0x100;
    esp_restart();
  });
}
}  // namespace esphome::xiaomi_lightbar
