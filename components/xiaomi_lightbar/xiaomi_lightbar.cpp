// SPDX-License-Identifier: GPL-3.0-or-later
#include "xiaomi_lightbar.h"
#include "esphome/core/application.h"
#include "esphome/core/log.h"
#include "esp_attr.h"
#include "esp_random.h"
#include "esp_system.h"
#include "radio.h"
#include <algorithm>
#include <cmath>

namespace esphome::xiaomi_lightbar {
static const char *const TAG = "xiaomi_lightbar";
static constexpr char AXES[] = {'L', 'T'};
static constexpr uint32_t MARK = 0x4C420201;
static constexpr uint32_t SEND_TIMER = 1;

// Only remember estimates across our own software reboot. Never retain a
// queued command, and never write flash as the user drags a slider.
struct Result {
  uint32_t mark;
  uint8_t sequence;
  int8_t levels[2];
  uint8_t frames;
};
static RTC_NOINIT_ATTR Result previous;

void Lightbar::setup() {
  if (esp_reset_reason() == ESP_RST_SW && previous.mark == MARK) {
    sequence_ = previous.sequence;
    if (previous.frames) {
      ESP_LOGI(TAG, "Completed %u frames through sequence %u", previous.frames, sequence_);
      for (unsigned i = 0; i < 2; ++i) {
        int value = lamp_display(AXES[i], previous.levels[i]);
        if (value >= 0) {
          levels_[i] = previous.levels[i];
          if (sliders_[i]) sliders_[i]->publish_state(value);
        }
      }
    } else {
      ESP_LOGW(TAG, "Previous radio command did not complete");
    }
  } else {
    sequence_ = esp_random() & 0xFF;
  }
  previous.mark = 0;
}

void Lightbar::request(char action, int steps) {
  if (busy_ || button_) return;
  button_ = action;
  steps_ = steps;
  set_timeout(SEND_TIMER, 150, [this]() { flush_(); });
}

void Lightbar::set_target(unsigned index, float value) {
  if (busy_ || button_ || index > 1 || !std::isfinite(value) || value < 0 || value > 6500) return;
  int level = lamp_level(AXES[index], std::lround(value));
  if (level < 0) return;
  pending_[index] = level;
  // A named timeout replaces the earlier one. Both axes share the deadline.
  set_timeout(SEND_TIMER, 700, [this]() { flush_(); });
}

void Lightbar::flush_() {
  if (busy_) return;
  lamp_batch_t batch{};
  for (unsigned i = 0; i < 2; ++i) {
    if (pending_[i] < 0) continue;
    if (!lamp_add_target(&batch, remote_, sequence_, AXES[i], pending_[i])) return;
    levels_[i] = pending_[i];
  }
  if (button_) {
    if (batch.count >= LAMP_MAX_FRAMES ||
        !lamp_frame(batch.frames[batch.count], remote_, sequence_ + batch.count + 1, button_, steps_))
      return;
    ++batch.count;
    for (unsigned i = 0; i < 2; ++i) {
      if (button_ == AXES[i] && levels_[i] >= 0)
        levels_[i] = std::clamp(levels_[i] + steps_, 0, 15);
    }
  }
  if (!batch.count) return;
  busy_ = true;
  ESP_LOGI(TAG, "Leaving Wi-Fi for %u light bar frames", batch.count);
  App.safe_shutdown(1000);
  previous = {MARK, static_cast<uint8_t>(sequence_ + batch.count), {-1, -1}, 0};
  if (lightbar_transmit(&batch)) {
    previous.levels[0] = levels_[0];
    previous.levels[1] = levels_[1];
    previous.frames = batch.count;
  }
  esp_restart();
}
}  // namespace esphome::xiaomi_lightbar
