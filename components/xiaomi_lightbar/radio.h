// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "lamp.h"
#ifdef __cplusplus
extern "C" {
#endif
bool lightbar_transmit(const lamp_batch_t *batch);
#ifdef __cplusplus
}
#endif
