/**
 * @file wifi.c
 * @brief Saved profile recovery and interactive network selection.
 * SPDX-License-Identifier: GPL-3.0-only
 */
#include <string.h>

#include "ui.h"

enum {
  SCAN_START = 16,
  SCAN_STATUS,
  SCAN_RESULT,
  CONNECT,
  STATUS,
  PROFILE_STATUS = 32,
  PROFILE_CONNECT,
  PROFILE_SAVE,
  PROFILE_DELETE
};
/** Index, password length and up to 63 password bytes. */
static uint8_t credentials[65];
/** SSIDs are retained for the selected network's password prompt. */
static uint8_t names[9][27];
/** Radio security classes indexed by the displayed network number. */
static uint8_t security[9];
/** Last WIFI_STATUS, or 0x80 when no valid status was received. */
static uint8_t last_status;

/**
 * @brief Clear the password even when an editor was cancelled.
 */
static void wipe(void) {
  volatile uint8_t *p = credentials + 1;
  uint8_t n = 64;
  while (n--) *p++ = 0;
}

/**
 * @brief Wait for profile storage or IP acquisition with a bounded deadline.
 * @param[in] op Profile or connection status opcode.
 * @return True on completion.
 */
static uint8_t poll(uint8_t op) {
  /* Allow for the Pico's 15-second radio startup before profile loading. */
  uint16_t tries = op == STATUS ? 350 : 160;
  while (tries--) {
    platform_spin(22, 34);
    platform_wait_ticks(5);
    if (op == PROFILE_STATUS) {
      if (!query(PROFILE_STATUS, 2)) return 0;
      if (reply.payload[0] != 2)
        return reply.payload[0] == 1 && !reply.payload[1];
    } else {
      if (!query(STATUS, 1)) {
        last_status = 0x80;
        return 0;
      }
      last_status = reply.payload[0];
      if (last_status != 1) return last_status == 2;
    }
  }
  return 0;
}

/**
 * @brief Offer retry, manual setup and deletion when a saved login fails.
 * @return True after successfully reusing the profile.
 */
static uint8_t reconnect(void) {
  uint8_t k;
  if (!query(PROFILE_STATUS, 2) || reply.payload[0] != 1) return 0;
  for (;;) {
    show(UI_PROFILE);
    if (query(PROFILE_CONNECT, 0) && poll(PROFILE_STATUS) && poll(STATUS))
      return 1;
    show(UI_RECOVER);
    do {
      k = key();
    } while (k != 'v' && k != 'n' && k != 'o');
    if (k == 'n') return 0;
    if (k == 'v') {
      show(UI_DELETE);
      if (query(PROFILE_DELETE, 0)) poll(PROFILE_STATUS);
      return 0;
    }
  }
}

/**
 * @brief Read at most nine validated records and present them together.
 * @return Number of available keys or zero on scan failure.
 */
static uint8_t scan(void) {
  uint8_t i, j, count, n;
  const uint8_t *p;
  uint8_t *line;
  show(UI_SCAN);
  if (!query(SCAN_START, 0)) return 0;
  for (i = 0; i < 100; i++) {
    platform_wait_ticks(5);
    if (!query(SCAN_STATUS, 3)) return 0;
    if (reply.payload[0] == 2) break;
    if (reply.payload[0] != 1) return 0;
  }
  if (i == 100) return 0;
  count = reply.payload[1];
  if (count > 9) count = 9;
  if (!count) return 0;
  compose(UI_NETWORKS);
  *CELL(22, 5) = '0' + count;
  for (i = 0; i < count; i++) {
    if (!command(SCAN_RESULT, &i, 1) || reply.payload_length < 5) return 0;
    p = reply.payload;
    n = p[3];
    if (p[0] != i || p[2] > 2 || !n || n > 32 || reply.payload_length != 4 + n)
      return 0;
    security[i] = p[2];
    line = CELL(8 + i, 0);
    line[2] = 6;
    line[3] = '1' + i;
    line[4] = 18;
    line[5] = '4';
    if (p[1] >= 0xb5) line[6] = '4';
    if (p[1] >= 0xbd) line[7] = '4';
    if (p[1] >= 0xc9) line[8] = '4';
    line[9] = 3;
    line[10] = " *!"[security[i]];
    line[11] = 7;
    if (n > 27) n = 27;
    for (j = 0; j < n; j++) {
      uint8_t c = p[4 + j];
      line[12 + j] = c < 32 || c >= 127 ? '?' : c == '#' ? 0x5f : c;
    }
    memcpy(names[i], line + 12, 27);
  }
  PRESENT();
  return count;
}

/**
 * @brief Choose the privacy mode before each password attempt.
 * @return False when STOP returns to the list.
 */
static uint8_t password(void) {
  uint8_t k, again = 0;
  for (;;) {
    wipe();
    compose(UI_VISIBILITY);
    *CELL(7, 2) = 3;
    memcpy(CELL(7, 3), names[credentials[0]], 27);
    if (again) memcpy(CELL(20, 3), "\003Te kort. Typ minimaal 8 tekens.", 32);
    PRESENT();
    do {
      k = key();
    } while (k != 'j' && k != 'n' && k != P2000T_KEY_STOP);
    if (k == P2000T_KEY_STOP) return 0;
    compose(UI_PASSWORD);
    *CELL(7, 2) = 3;
    memcpy(CELL(7, 3), names[credentials[0]], 27);
    memcpy(CELL(10, 2), k == 'n' ? "\007Verborgen" : "\007Zichtbaar", 10);
    PRESENT();
    if (!edit(credentials + 1, 63, k == 'n')) return 0;
    if (credentials[1] >= 8) return 1;
    again = 1;
  }
}

/**
 * @brief Connect and optionally save credentials on PORT2.
 * @return A recovery layout, or zero when connected.
 */
static uint8_t manual(void) {
  uint8_t n = scan(), k, attempt;
  if (!n) return UI_EMPTY;
  for (;;) {
    do {
      k = key();
      if (k == P2000T_KEY_STOP) return UI_CANCEL;
    } while (k < '1' || k >= '1' + n);
    credentials[0] = k - '1';
    if (security[credentials[0]] == 2) return UI_UNSUPPORTED;
    if (!security[credentials[0]] || password()) break;
    wipe();
    n = scan();
    if (!n) return UI_EMPTY;
  }
  show(UI_CONNECT);
  for (attempt = 1; attempt <= 3; attempt++) {
    last_status = 0x80;
    platform_write_u8(20, 20, attempt);
    if (command(CONNECT, credentials, 2 + credentials[1]) &&
        !reply.payload_length && poll(STATUS))
      break;
  }
  if (attempt > 3) return UI_FAILED;
  show(UI_SAVE);
  do {
    k = key();
  } while (k != 'j' && k != 'n');
  if (k == 'j') {
    show(UI_SAVING);
    show(command(PROFILE_SAVE, credentials + 1, 1 + credentials[1]) &&
                 !reply.payload_length && poll(PROFILE_STATUS)
             ? UI_SAVED
             : UI_SAVE_ERROR);
    platform_wait_ticks(60);
  }
  return 0;
}
void wifi(uint8_t startup) {
  static const char *const reasons[] = {
      "Netwerk niet gevonden", "Aanmelding geweigerd", "Mislukt of time-out",
      "Verbinding afgebroken"};
  uint8_t failure, k;
  if (!startup || !reconnect()) {
    for (;;) {
      failure = manual();
      wipe();
      if (!failure) break;
      if (!startup && failure == UI_CANCEL) return;
      compose(failure);
      if (startup) memset(CELL(22, 21), ' ', 18);
      PRESENT();
      if (failure == UI_FAILED) {
        uint8_t reason = last_status - 3;
        platform_write_hex(20, 25, last_status);
        platform_write_text(15, 9, reasons[reason < 3 ? reason : 3]);
      }
      for (;;) {
        k = key();
        if (k == 'o') break;
        if (!startup && k == P2000T_KEY_STOP) return;
      }
    }
  }
  show(UI_CONNECTED);
  platform_wait_ticks(15);
}
