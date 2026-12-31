// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "esphome/core/component.h"
#include "esphome/components/button/button.h"
#include "esphome/components/number/number.h"

namespace esphome::xiaomi_lightbar {

class Lightbar : public Component {
 public:
  void set_remote(uint32_t value) {
    remote_[0] = value >> 16;
    remote_[1] = value >> 8;
    remote_[2] = value;
  }
  void set_slider(unsigned index, number::Number *slider) { sliders_[index] = slider; }
  void setup() override;
  void request(char action, int steps);
  void set_target(unsigned index, float value);

 protected:
  void flush_();
  uint8_t remote_[3]{};
  uint8_t sequence_{};
  number::Number *sliders_[2]{};
  int8_t levels_[2]{-1, -1};
  int8_t pending_[2]{-1, -1};
  char button_{};
  int steps_{};
  bool busy_{false};
};

class TargetSlider : public number::Number {
 public:
  TargetSlider(Lightbar *parent, unsigned index) : parent_(parent), index_(index) {}

 protected:
  void control(float value) override { parent_->set_target(index_, value); }
  Lightbar *parent_;
  unsigned index_;
};

class RemoteButton : public button::Button {
 public:
  RemoteButton(Lightbar *parent, char action, int steps) : parent_(parent), action_(action), steps_(steps) {}

 protected:
  void press_action() override { parent_->request(action_, steps_); }
  Lightbar *parent_;
  char action_;
  int steps_;
};
}  // namespace esphome::xiaomi_lightbar
