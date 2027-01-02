# SPDX-License-Identifier: GPL-3.0-or-later
# Adapted from mb26-dev on 2027-01-01. See THIRD_PARTY_NOTICES.md.
"""Xiaomi MJGJD01YL remote over BLE 5 with Wi-Fi or C6 OpenThread."""

import re

import esphome.codegen as cg
import esphome.config_validation as cv
import esphome.final_validate as fv
from esphome.components import esp32
from esphome.components.const import CONF_DEVICE_TYPE
from esphome.const import CONF_ID, CONF_OPENTHREAD, CONF_POWER_SAVE_MODE, CONF_WIFI

DEPENDENCIES = ["esp32"]
AUTO_LOAD = ["button", "number"]
CONFLICTS_WITH = [
    "xiaomi_lightbar",
    "espnow",
    "esp32_ble",
    "esp32_ble_tracker",
    "esp32_ble_beacon",
]

CONF_REMOTE_ID = "remote_id"
CONF_SEND_TIME = "send_time"

ns = cg.esphome_ns.namespace("xiaomi_lightbar_ble")
LightbarHub = ns.class_("LightbarHub", cg.Component)


def remote_id(value):
    value = cv.string_strict(value)
    if not re.fullmatch(r"[0-9a-fA-F]{6}", value):
        raise cv.Invalid("remote_id must be six hex digits in quotes")
    return value


CONFIG_SCHEMA = cv.All(
    cv.Schema(
        {
            cv.GenerateID(): cv.declare_id(LightbarHub),
            cv.Required(CONF_REMOTE_ID): remote_id,
            cv.Optional(CONF_SEND_TIME, default="240ms"): cv.All(
                cv.positive_time_period_milliseconds,
                cv.Range(
                    min=cv.TimePeriod(milliseconds=40), max=cv.TimePeriod(seconds=1)
                ),
            ),
        }
    ).extend(cv.COMPONENT_SCHEMA),
    cv.only_on_esp32,
    esp32.only_on_variant(supported=[esp32.VARIANT_ESP32S3, esp32.VARIANT_ESP32C6]),
)


def validate_coexistence(config):
    full = fv.full_config.get()
    lights = [
        item
        for item in full.get("light", [])
        if item.get("platform") == "xiaomi_lightbar_ble"
    ]
    if len(lights) != 1:
        raise cv.Invalid(
            "Configure exactly one xiaomi_lightbar_ble light for this dial"
        )
    if CONF_OPENTHREAD in full:
        if (
            esp32.get_esp32_variant() != esp32.VARIANT_ESP32C6
            or CONF_WIFI in full
            or full[CONF_OPENTHREAD][CONF_DEVICE_TYPE] != "MTD"
        ):
            raise cv.Invalid("Use OpenThread on an ESP32-C6 as an MTD without Wi-Fi")
    elif CONF_WIFI not in full:
        raise cv.Invalid("Configure Wi-Fi or OpenThread for the light bar")
    elif full[CONF_WIFI][CONF_POWER_SAVE_MODE] != "LIGHT":
        raise cv.Invalid("Set wifi power_save_mode to light for BLE coexistence")
    return config


FINAL_VALIDATE_SCHEMA = validate_coexistence


async def to_code(config):
    esp32.request_bluetooth()
    esp32.request_software_coexistence()
    esp32.add_idf_sdkconfig_option("CONFIG_BT_CONTROLLER_ONLY", True)
    var = cg.new_Pvariable(config[CONF_ID])
    await cg.register_component(var, config)
    cg.add(var.set_remote_id(int(config[CONF_REMOTE_ID], 16)))
    cg.add(var.set_send_time(config[CONF_SEND_TIME].total_milliseconds))
