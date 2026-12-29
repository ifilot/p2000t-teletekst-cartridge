/**
 * @file menu.c
 * @brief Source selection, persistent preferences and international lists.
 * SPDX-License-Identifier: GPL-3.0-only
 */
#include <string.h>

#include "ui.h"

/** Custom addresses stay available for this session on P2WP/4. */
static uint8_t address[97];

/**
 * @brief Save one setting and wait for an exact read-back from flash.
 * @param[in] load Read opcode. The matching write opcode immediately follows.
 * @param[in] data Expected record.
 * @param[in] size Record size.
 * @return True when the saved setting matches.
 */
static uint8_t save(uint8_t load, const uint8_t *data, uint8_t size) {
  uint8_t tries = 75;
  if (!command(load + 1, data, size)) return 0;
  while (tries--) {
    platform_wait_ticks(1);
    if (query(load, size)) return memcmp(data, reply.payload, size) == 0;
    if (reply.remote_error != P2WP_ERROR_WIFI_BUSY) break;
  }
  return 0;
}

/**
 * @brief Stage a URL in the fetch suffix, committing only after acceptance.
 * @param[in] automatic Use the stored URL without presenting the editor.
 * @return True if the suffix now contains an accepted URL.
 */
static uint8_t custom(uint8_t automatic) {
  uint8_t *url = request_data + 4;
  if (session.version >= 5 &&
      command(P2WP_TYPE_TELETEKST_CUSTOM_URL_LOAD, 0, 0) &&
      reply.payload_length && reply.payload[0] <= 96 &&
      reply.payload_length == 1 + reply.payload[0])
    memcpy(address, reply.payload, reply.payload_length);
  memcpy(url, address, address[0] + 1);
  if (automatic) return url[0] != 0;
  show(UI_SERVER);
  while (edit(url, 96, 0)) {
    if (!url[0]) continue;
    if (session.version < 5 ||
        save(P2WP_TYPE_TELETEKST_CUSTOM_URL_LOAD, url, url[0] + 1)) {
      memcpy(address, url, url[0] + 1);
      return 1;
    }
    platform_clear_line(20);
    platform_write_text(20, 2, "\003Opslaan mislukt. Probeer opnieuw.");
  }
  return 0;
}

/**
 * @brief Restyle the four PORT2 catalogue groups without changing wire IDs.
 * @return True after choosing a valid channel.
 */
static uint8_t channels(void) {
  uint8_t group = 0, i, k, n;
  for (;;) {
    const uint8_t *list = catalogue(group);
    if (!list) return 0;
    compose(UI_CHANNELS);
    *CELL(6, 35) = '1' + group;
    n = group == 3 ? 8 : 9;
    *CELL(20, 5) = '0' + n;
    /* Drop the unavailable edge command, keeping the key strip left-aligned. */
    if (!group) {
      memmove(CELL(22, 2), CELL(22, 13), 24);
      memset(CELL(22, 26), ' ', 13);
    }
    if (group == 3) {
      memcpy(CELL(22, 13), CELL(22, 26), 11);
      memset(CELL(22, 24), ' ', 15);
    }
    for (i = 0; i < n; i++) {
      uint8_t *line = CELL(8 + i, 2);
      line[0] = 6;
      line[1] = '1' + i;
      line[4] = 7;
      memcpy(line + 5, list + 204 + 40 * i, 32);
    }
    PRESENT();
    for (;;) {
      k = key();
      if (k == P2000T_KEY_STOP) return 0;
      if (k >= '1' && k < '1' + n) {
        request_data[4] = group * 9 + k - '1';
        return 1;
      }
      if ((k == 'n' || k == P2000T_KEY_RIGHT) && group < 3) {
        ++group;
        break;
      }
      if ((k == 'p' || k == P2000T_KEY_LEFT) && group) {
        --group;
        break;
      }
    }
  }
}

/**
 * @brief Dim an inactive number and show the required protocol beside it.
 * @param[in] row Source row on the menu.
 * @param[in] version First supported P2WP version as a single digit.
 */
static void unavailable(uint8_t row, uint8_t version) {
  uint8_t *line = CELL(row, 0);
  line[2] = 7;
  line[6] = ' ';
  memcpy(line + 29, "\003P2WP/", 6);
  line[35] = version;
}

/**
 * @brief Render only actionable shortcuts and annotate unavailable sources.
 * @param[in] id Stored P2WP setting or NONE.
 * @param[in] failed True after a rejected settings change.
 */
static void menu(uint8_t id, uint8_t failed) {
  uint8_t v = session.version;
  compose(UI_SOURCES);
  if (v < 8) {
    unavailable(11, '8');
    if (v < 7) unavailable(9, '7');
    if (v < 4) unavailable(13, '4');
    memcpy(CELL(20, 2), "\003P2WP/0 actief. Update de Pico.", 31);
    *CELL(20, 8) = '0' + v;
    memcpy(CELL(22, 3), v == 7 ? "1/2/0  " : "1/0    ", 7);
  }
  if (v < 6) {
    memset(CELL(18, 0), ' ', 40);
    memcpy(CELL(18, 2), "\007Autostart vereist P2WP/6", 25);
    memset(CELL(22, 2), ' ', 37);
    memcpy(CELL(22, 2),
           v < 4 ? "\0031\007Kies    \003H\007Hulp"
                 : "\0030/1\007Kies  \003H\007Hulp",
           18);
  } else {
    const char *label = id == 1   ? "NOS"
                        : id == 3 ? "Archief"
                        : id == 0 ? "Eigen server"
                                  : "Uit";
    memcpy(CELL(18, 25), label, strlen(label));
  }
  if (failed) memcpy(CELL(20, 2), "\003Niet bewaard. Probeer opnieuw.", 31);
  PRESENT();
}

/**
 * @brief Resolve a source using its stable P2WP settings identifier.
 * @param[in] id Source identifier, independent of the displayed key.
 * @param[in] automatic Skip the custom editor for automatic selection.
 * @return Wire provider or NONE.
 */
static uint8_t select_source(uint8_t id, uint8_t automatic) {
  if (id == 1) return NOS;
  if (id == 3 && session.version >= 7) return ARCHIVE;
  if (!id && session.version >= 4 && custom(automatic)) return CUSTOM;
  if (id == 4 && !automatic && session.version >= 8 && channels())
    return INTERNATIONAL;
  return NONE;
}
void sources(uint8_t automatic) {
  /* Keys 0..3 select Custom, NOS, Archive and International. The original
     P2WP settings IDs stay fixed so a retired saved 2 cannot start Archive. */
  static const uint8_t choices[] = {0, 1, 3, 4};
  uint8_t saved = NONE, source = NONE, k, next, failed = 0;
  if (session.version >= 6 && query(P2WP_TYPE_TELETEKST_SETTINGS_LOAD, 1)) {
    k = reply.payload[0];
    if (k == 0 || k == 1 || (k == 3 && session.version >= 7)) saved = k;
  }
  if (automatic) source = select_source(saved, 1);
  for (;;) {
    if (source != NONE) {
      if (viewer(source, automatic)) wifi(0);
      source = NONE;
    }
    automatic = 0;
    menu(saved, failed);
    failed = 0;
    k = key();
    if (k == 'h')
      help();
    else if (k == 'a' && session.version >= 6) {
      next = saved == NONE                        ? 1
             : saved == 0                         ? NONE
             : saved == 1 && session.version >= 7 ? 3
                                                  : 0;
      if (save(P2WP_TYPE_TELETEKST_SETTINGS_LOAD, &next, 1))
        saved = next;
      else
        failed = 1;
    } else if (k >= '0' && k <= '3')
      source = select_source(choices[k - '0'], 0);
  }
}
