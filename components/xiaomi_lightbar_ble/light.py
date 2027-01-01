# SPDX-License-Identifier: GPL-3.0-or-later
# Adapted from mb26-dev on 2027-01-01. See THIRD_PARTY_NOTICES.md.
import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.components import button, light, number
from esphome.const import CONF_DEFAULT_TRANSITION_LENGTH, CONF_OUTPUT_ID

from . import LightbarHub, ns

CONF_HUB_ID = "xiaomi_lightbar_ble_id"
LightbarLight = ns.class_("LightbarLight", light.LightOutput, cg.Component)

RemoteButton = ns.class_("RemoteButton", button.Button)
TargetSlider = ns.class_("TargetSlider", number.Number)
SLIDERS = {
    "brightness": ("mdi:brightness-6", "%", 0, 100, 1),
    "color_temperature": ("mdi:thermometer", "K", 2700, 6500, 100),
}
STEPS = "steps"
COMMANDS = {
    "sync_power": ("S", 0, "mdi:sync"),
    "resend": ("R", 0, "mdi:send"),
    "toggle": ("P", 0, "mdi:power"),
    "brighter": ("L", 1, "mdi:brightness-7"),
    "dimmer": ("L", -1, "mdi:brightness-5"),
    "cooler": ("T", 1, "mdi:snowflake"),
    "warmer": ("T", -1, "mdi:weather-sunny"),
}


def command_schema(direction, icon):
    schema = button.button_schema(RemoteButton, icon=icon)
    if direction:
        schema = schema.extend(
            {cv.Optional(STEPS, default=1): cv.int_range(min=1, max=4)}
        )
    return schema


CONFIG_SCHEMA = light.BRIGHTNESS_ONLY_LIGHT_SCHEMA.extend(
    {
        cv.GenerateID(CONF_OUTPUT_ID): cv.declare_id(LightbarLight),
        cv.GenerateID(CONF_HUB_ID): cv.use_id(LightbarHub),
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
        # The lamp moves in 16 steps and every step needs a radio command, so no fading.
        cv.Optional(
            CONF_DEFAULT_TRANSITION_LENGTH, default="0s"
        ): cv.positive_time_period_milliseconds,
    }
)


async def to_code(config):
    var = cg.new_Pvariable(config[CONF_OUTPUT_ID])
    await cg.register_component(var, {})
    await light.register_light(var, config)
    hub = await cg.get_variable(config[CONF_HUB_ID])
    cg.add(var.set_hub(hub))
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
