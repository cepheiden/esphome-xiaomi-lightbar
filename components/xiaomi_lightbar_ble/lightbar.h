// SPDX-License-Identifier: GPL-3.0-or-later
// Adapted from mb26-dev on 2027-01-01. See THIRD_PARTY_NOTICES.md.
#pragma once
#include <atomic>
#include "esphome/components/button/button.h"
#include "esphome/components/number/number.h"
#include "esphome/components/light/light_output.h"
#include "esphome/core/component.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"

namespace esphome::xiaomi_lightbar_ble {

// Command codes of the dial, see lamperez/xiaomi-lightbar-nrf24.
static constexpr uint8_t OP_POWER = 1;
static constexpr uint8_t OP_COOLER = 2;
static constexpr uint8_t OP_BRIGHTER = 4;
static constexpr int MAX_LEVEL = 15;

// Owns the Bluetooth controller. All radio work runs in its own task.
class LightbarHub : public Component {
 public:
  struct Command {
    uint8_t op;
    int8_t step;
  };

  void setup() override;
  void dump_config() override;
  float get_setup_priority() const override { return setup_priority::AFTER_WIFI; }
  void set_remote_id(uint32_t id) { this->remote_id_ = id; }
  void set_send_time(uint32_t ms) { this->send_time_ = ms; }
  uint32_t get_send_time() const { return this->send_time_; }

  void toggle_power() {
    const Command cmd{OP_POWER, 0};
    this->queue_(&cmd, 1);
  }
  void relative(unsigned axis, int delta) {
    const uint8_t op = axis == 0 ? (delta > 0 ? OP_BRIGHTER : 5) : (delta > 0 ? OP_COOLER : 3);
    const Command cmd{op, static_cast<int8_t>(delta)};
    this->queue_(&cmd, 1);
  }
  // Absolute level. The first frame saturates at the minimum without being shown, the second applies the level.
  void set_level(uint8_t op, int level) {
    const Command cmds[2] = {{op, -16}, {op, (int8_t) level}};
    this->queue_(cmds, 2);
  }
  bool busy() const { return this->pending_ > 0; }
  uint32_t frames_sent() const { return this->frames_; }
  uint32_t errors() const { return this->errors_; }

 protected:
  void queue_(const Command *commands, int count);
  void task_();
  bool configure_();
  void transmit_(const Command &cmd);
  int hci_(uint16_t opcode, const uint8_t *data, uint8_t len);

  uint32_t remote_id_{0};
#ifdef USE_OPENTHREAD
  uint32_t idle_poll_ms_{0};
#endif
  std::atomic<uint32_t> send_time_{240};
  std::atomic<int> pending_{0};
  std::atomic<uint32_t> frames_{0};
  std::atomic<uint32_t> errors_{0};
  QueueHandle_t commands_{nullptr};
  uint8_t sequence_{0};
};

// The lamp sends nothing back, so the state is an estimate.
class LightbarLight : public light::LightOutput, public Component {
 public:
  void set_hub(LightbarHub *hub) { this->hub_ = hub; }
  light::LightTraits get_traits() override;
  void setup_state(light::LightState *state) override { this->state_ = state; }
  // update_state runs synchronously, including during setup and display-only changes.
  void update_state(light::LightState *state) override;
  void write_state(light::LightState *) override {}
  void set_slider(unsigned index, number::Number *slider) { sliders_[index] = slider; }
  void set_target(unsigned axis, float value);
  void request(char action, int steps);
  void loop() override;
  // Flip the shown power state without sending anything.
  void sync_power();
  // Send brightness and color again, for example after the dial was used.
  void resend();

 protected:
  number::Number *sliders_[2]{};
  bool force_[2]{};
  struct Levels {
    bool on{false};
    int brightness{MAX_LEVEL};
    int color{0};
  };
  LightbarHub *hub_{nullptr};
  light::LightState *state_{nullptr};
  Levels want_;
  Levels sent_;
  bool adopt_{true};  // take the next state over without sending (boot, sync)
  bool dirty_{false};
  uint32_t dirty_since_{0};
};

class TargetSlider : public number::Number {
 public:
  TargetSlider(LightbarLight *parent, unsigned index) : parent_(parent), index_(index) {}

 protected:
  void control(float value) override { parent_->set_target(index_, value); }
  LightbarLight *parent_;
  unsigned index_;
};

class RemoteButton : public button::Button {
 public:
  RemoteButton(LightbarLight *parent, char action, int steps) : parent_(parent), action_(action), steps_(steps) {}

 protected:
  void press_action() override { parent_->request(action_, steps_); }
  LightbarLight *parent_;
  char action_;
  int steps_;
};
}  // namespace esphome::xiaomi_lightbar_ble
