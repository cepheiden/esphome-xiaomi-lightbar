# SPDX-License-Identifier: GPL-3.0-or-later
"""Xiaomi Mi Computer Monitor Light Bar remote for ESP32-S3."""

import re

import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.components import button, esp32, number
from esphome.const import CONF_ID
from esphome.core import CORE

DEPENDENCIES = ["esp32", "wifi", "api"]
AUTO_LOAD = ["button", "number"]
CONFLICTS_WITH = ["esp32_ble", "esp32_ble_tracker", "esp32_ble_beacon", "espnow"]

ns = cg.esphome_ns.namespace("xiaomi_lightbar")
Lightbar = ns.class_("Lightbar", cg.Component)
RemoteButton = ns.class_("RemoteButton", button.Button)
TargetSlider = ns.class_("TargetSlider", number.Number)
SLIDERS = {
    "brightness": ("mdi:brightness-6", "%", 0, 100, 1),
    "color_temperature": ("mdi:thermometer", "K", 2700, 6500, 100),
}
REMOTE = "remote_id"
STEPS = "steps"
COMMANDS = {
    "toggle": ("P", 0, "mdi:power"),
    "brighter": ("L", 1, "mdi:brightness-7"),
    "dimmer": ("L", -1, "mdi:brightness-5"),
    "cooler": ("T", 1, "mdi:snowflake"),
    "warmer": ("T", -1, "mdi:weather-sunny"),
}


def remote_id(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-fA-F0-9]{6}", value):
        raise cv.Invalid("Expected a quoted six-digit hex remote ID, e.g. '123ABC'")
    return value


def validate_board(config):
    if CORE.target_framework != "esp-idf" or esp32.idf_version() != cv.Version(5, 5, 5):
        raise cv.Invalid("The radio backend requires ESP-IDF 5.5.5")
    return config


def command_schema(direction, icon):
    schema = button.button_schema(RemoteButton, icon=icon)
    if direction:
        schema = schema.extend(
            {cv.Optional(STEPS, default=1): cv.int_range(min=1, max=4)}
        )
    return schema


CONFIG_SCHEMA = cv.All(
    cv.Schema(
        {
            cv.GenerateID(): cv.declare_id(Lightbar),
            cv.Required(REMOTE): remote_id,
            **{
                cv.Optional(key): number.number_schema(
                    TargetSlider, icon=icon, unit_of_measurement=unit
                )
                for key, (icon, unit, *_) in SLIDERS.items()
            },
            **{
                cv.Optional(key): command_schema(direction, icon)
                for key, (_, direction, icon) in COMMANDS.items()
            },
        }
    ).extend(cv.COMPONENT_SCHEMA),
    cv.has_at_least_one_key(*COMMANDS, *SLIDERS),
    esp32.only_on_variant(supported=[esp32.VARIANT_ESP32S3]),
    validate_board,
)


async def to_code(config):
    esp32.add_idf_sdkconfig_option("CONFIG_ESP_PHY_ENABLE_CERT_TEST", True)
    var = cg.new_Pvariable(config[CONF_ID])
    await cg.register_component(var, config)
    cg.add(var.set_remote(int(config[REMOTE], 16)))
    for key, (action, direction, _) in COMMANDS.items():
        if key in config:
            item = config[key]
            await button.new_button(
                item, var, ord(action), direction * item.get(STEPS, 1)
            )
    for index, (key, (_, _, low, high, step)) in enumerate(SLIDERS.items()):
        if key in config:
            slider = await number.new_number(
                config[key], var, index, min_value=low, max_value=high, step=step
            )
            cg.add(var.set_slider(index, slider))
