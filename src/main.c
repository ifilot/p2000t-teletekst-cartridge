/**
 * @file main.c
 * @brief Boot, negotiate PORT2 and dispatch the interactive workflows.
 * SPDX-License-Identifier: GPL-3.0-only
 */
#include "ui.h"

p2wp_session_t session;
p2wp_response_t reply;

uint8_t command(uint8_t type, const uint8_t *data, uint8_t size) {
  reply.remote_error = 0;
  return p2wp_request(&session, type, data, size, &reply) == P2WP_OK;
}
uint8_t query(uint8_t type, uint8_t size) {
  return command(type, 0, 0) && reply.payload_length == size;
}

/**
 * @brief Count down in monitor ticks, allowing a key to cancel autostart.
 * @return True after sixty seconds without input.
 */
static uint8_t opening(void) {
  uint16_t tick;
  uint8_t seconds = 60;
  show(UI_OPENING);
  tick = platform_clock();
  if (platform_rom_error()) {
    platform_clear_line(16);
    platform_clear_line(18);
    platform_write_text(16, 10, "ROM-controle mislukt");
    platform_halt();
  }
  while (seconds) {
    if (platform_key_status()) {
      platform_read_key();
      return 0;
    }
    if ((uint16_t)(platform_clock() - tick) >= 50) {
      tick += 50;
      --seconds;
      platform_write_text(18, 20, "  ");
      platform_write_u8(18, seconds < 10 ? 21 : 20, seconds);
    }
  }
  return 1;
}

/**
 * @brief Own the only PORT2 session for the cartridge lifetime.
 * @return Unreachable after the terminal halt.
 */
int main(void) {
  uint8_t automatic = opening();
  enum p2wp_result result;
  show(UI_HELLO);
  result = p2wp_hello(&session);
  if (result != P2WP_OK) {
    show(result == P2WP_TIMEOUT        ? UI_ABSENT
         : result == P2WP_INCOMPATIBLE ? UI_PROTOCOL
                                       : UI_INVALID);
    platform_halt();
  }
  wifi(1);
  sources(automatic);
  return 0;
}
