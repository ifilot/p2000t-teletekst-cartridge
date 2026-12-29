/**
 * @file ui.c
 * @brief Compose shared literal rows and handle modal keyboard input.
 * SPDX-License-Identifier: GPL-3.0-only
 */
#include <stdint.h>
#include <string.h>
#define UI_IMPLEMENTATION
#include "build_info.h"
#include "ui.h"

uint8_t frame[960];

void compose(uint8_t id) {
  const uint8_t *ids = layouts[id];
  memset(frame, ' ', sizeof(frame));
  while (*ids) {
    const uint8_t *span = spans + positions[*ids++ - 1];
    uint16_t header = span[0] + ((uint16_t)span[1] << 8);
    memcpy(frame + (header & 1023), span + 2, header >> 10);
  }
}
void show(uint8_t id) {
  compose(id);
  PRESENT();
}
/**
 * @brief Preserve STOP before converting the monitor matrix code to text.
 * @return Case-sensitive input byte.
 */
static uint8_t input(void) {
  uint8_t raw = platform_read_key();
  return raw == 0x58 || raw == P2000T_KEY_STOP ? P2000T_KEY_STOP
                                               : platform_translate_key(raw);
}
uint8_t key(void) { return platform_lower_ascii(input()); }
void help(void) {
  do {
    show(UI_HELP);
    if (key() != '2') break;
    compose(UI_INFO);
    memcpy(CELL(10, 16), P2WP_BUILD_TIMESTAMP,
           sizeof(P2WP_BUILD_TIMESTAMP) - 1);
    PRESENT();
  } while (key() == '1');
}

uint8_t edit(uint8_t *data, uint8_t limit, uint8_t masked) {
  uint8_t row = limit == 96 ? 8 : 12;
  uint8_t count = limit == 96 ? 30 : 28;
  uint8_t i = 0, c, n = *data;
  for (;;) {
    if (i < n) {
      c = data[++i];
      c = masked ? '*' : c == '#' ? 0x5f : c;
      platform_write_bytes(row + ((i - 1) >> 5), 4 + ((i - 1) & 31), &c, 1);
      continue;
    }
    platform_write_text(row - 2, count, "  ");
    platform_write_u8(row - 2, count + (n < 10), n);
    if (n < limit) platform_write_text(row + (n >> 5), 4 + (n & 31), "\177");
    c = input();
    if (c == P2000T_KEY_STOP) return 0;
    if (c == 13) {
      *data = n;
      return 1;
    }
    if (c == 8 && n) {
      if (n < limit) platform_write_text(row + (n >> 5), 4 + (n & 31), " ");
      i = --n;
    } else if (c >= 32 && c < 127 && n < limit)
      data[++n] = c;
  }
}
