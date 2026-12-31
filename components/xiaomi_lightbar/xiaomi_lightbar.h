// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "esphome/core/component.h"
#include "esphome/components/button/button.h"

namespace esphome::xiaomi_lightbar {

class Lightbar : public Component {
 public:
  void set_remote(uint32_t value) {
    remote_[0] = value >> 16;
    remote_[1] = value >> 8;
    remote_[2] = value;
  }
  void setup() override;
  void request(char action, int steps);

 protected:
  uint8_t remote_[3]{};
  uint8_t sequence_{};
  bool busy_{false};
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
