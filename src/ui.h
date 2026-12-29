/**
 * @file ui.h
 * @brief One packed workspace for screen composition and viewer output.
 * SPDX-License-Identifier: GPL-3.0-only
 */
#ifndef PORT1_UI_H
#define PORT1_UI_H
#include "app.h"
#include "layouts.h"
/** Staging frame. Callers must finish composing before presenting it. */
extern uint8_t frame[960];
/** Address of a zero-based packed display cell. */
#define CELL(y, x) (frame + 40u * (y) + (x))
/** Copy the packed frame to the visible columns of video RAM. */
#define PRESENT() platform_present_screen(frame)
/**
 * @brief Compose a menu without presenting it.
 * @param[in] id Layout from screens.py.
 */
void compose(uint8_t id);
/**
 * @brief Present a complete static menu.
 * @param[in] id Layout from screens.py.
 */
void show(uint8_t id);
/**
 * @brief Read one case-insensitive command or a special key.
 * @return Normalized command byte.
 */
uint8_t key(void);
/**
 * @brief Show the keyboard and build reference until dismissed.
 */
void help(void);
/**
 * @brief Edit a server URL or password across 32-column input rows.
 * @param[in,out] data Length byte followed by input storage.
 * @param[in] limit Field capacity (96 for URL, 63 for password).
 * @param[in] masked Replace visible input with stars.
 * @return True on Enter, false on STOP.
 */
uint8_t edit(uint8_t *data, uint8_t limit, uint8_t masked);
#endif
