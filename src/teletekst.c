/**
 * @file teletekst.c
 * @brief Fetch complete frames and navigate pages without modifying provider
 * data.
 * SPDX-License-Identifier: GPL-3.0-only
 */
#include <string.h>

#include "ui.h"

uint8_t request_data[101];
/** Unmodified page for redraw, concealment and catalogue selection. */
static uint8_t page[960];
/** Link status and navigation metadata for the last completed request. */
static uint8_t metadata[21];
/** Clock ABI used by platform.asm: h,m,s,d,m,y,weekday,valid,date,phase,tick16.
 */
static uint8_t clock_data[12];
/** Requested page number. */
static uint16_t number;
/** Monitor tick of the next rotation. */
static uint16_t deadline;
/** Requested subpage. */
static uint8_t sub;
/** Whether conceal controls are overridden. */
static uint8_t reveal;
/** Hold automatic navigation. */
static uint8_t paused;
/** Follow the next page link after the last subpage. */
static uint8_t automatic;
/** Current nonzero fetch error, or zero for a visible page. */
static uint8_t error;
/** One extra hop to the default subpage at the end of a cycle. */
static uint8_t cycling;
/** Number of digits currently covering the header. */
static uint8_t digits;

/**
 * @brief Issue a page request and read all four chunks into staging RAM.
 * @param[in] source Wire provider.
 * @return Zero for success or a provider or transport error code.
 */
static uint8_t download(uint8_t source) {
  uint8_t chunk, size = 4, v = session.version;
  uint8_t expected = v >= 7 ? 21 : v >= 4 ? 17 : v == 3 ? 13 : 5;
  uint16_t tries = 1875;
  uint8_t *dest = frame;
  request_data[0] = (uint8_t)number;
  request_data[1] = number >> 8;
  request_data[2] = sub;
  request_data[3] = source;
  if (source == CUSTOM) size = 5 + request_data[4];
  if (source == INTERNATIONAL) size = 5;
  if (!command(P2WP_TYPE_TELETEKST_FETCH_START, request_data, size) ||
      reply.payload_length)
    return 0x82;
  while (tries--) {
    platform_spin(0, 0);
    platform_wait_ticks(2);
    if (!query(P2WP_TYPE_TELETEKST_FETCH_STATUS, expected)) return 0x82;
    if (reply.payload[0] == 3) break;
    if (reply.payload[0] == 4) {
      if (v >= 7) memcpy(metadata + 17, reply.payload + 17, 4);
      return reply.payload[1] ? reply.payload[1] : 0x82;
    }
    if (reply.payload[0] != 1 && reply.payload[0] != 2) return 0x82;
  }
  if (reply.payload[0] != 3) return 0x81;
  if (reply.payload[4] > 99) return 0x82;
  /* Subpages may omit the links supplied by the default page. */
  if (sub && v >= 4) {
    memcpy(metadata, reply.payload, 13);
    if (reply.payload[13] || reply.payload[14])
      memcpy(metadata + 13, reply.payload + 13, 2);
    if (reply.payload[15] || reply.payload[16])
      memcpy(metadata + 15, reply.payload + 15, 2);
  } else
    memcpy(metadata, reply.payload, expected);
  for (chunk = 0; chunk < 4; chunk++) {
    if (!command(P2WP_TYPE_TELETEKST_FETCH_ROWS, &chunk, 1) ||
        reply.payload_length != 240)
      return 0x82;
    memcpy(dest, reply.payload, 240);
    dest += 240;
  }
  memcpy(page, frame, 960);
  return 0;
}
const uint8_t *catalogue(uint8_t group) {
  number = 100;
  sub = group;
  request_data[4] = NONE;
  return download(INTERNATIONAL) ? 0 : page;
}

/**
 * @brief Set a two-byte monitor tick deadline for clock updates.
 */
static void set_clock(void) {
  uint16_t next = platform_clock() + 25;
  memcpy(clock_data, metadata + 5, 3);
  memcpy(clock_data + 3, metadata + 9, 4);
  clock_data[7] = metadata[8] && request_data[3] != INTERNATIONAL;
  /* Both fields index fixed Dutch text tables in platform.asm. */
  clock_data[8] = clock_data[3] && clock_data[4] && clock_data[4] <= 12 &&
                  clock_data[6] < 7;
  clock_data[9] = 0;
  clock_data[10] = next;
  clock_data[11] = next >> 8;
}

/**
 * @brief Update the cached clock, keeping page input clear of the clock.
 */
static void clock_update(void) {
  uint8_t label[20], n, date;
  if (!platform_advance_clock(clock_data)) return;
  date = clock_data[8];
  if (error && digits) clock_data[8] = 0;
  n = platform_format_clock(clock_data, label);
  clock_data[8] = date;
  if (error && digits) platform_write_text(0, 21, "               ");
  platform_write_bytes(0, error ? (digits ? 27 : 40 - n) : 1, label, n);
}

/**
 * @brief Draw actionable errors separately from the service page.
 */
static void failure(void) {
  static const char *const reasons[] = {"Onbekend antwoord",
                                        "",
                                        "TLS mislukt",
                                        "Verzoek mislukt",
                                        "Netwerkfout",
                                        "",
                                        "Pagina te groot",
                                        "Ongeldige pagina",
                                        "",
                                        "DNS-fout",
                                        "Verbinden mislukt",
                                        "Verbinding gesloten",
                                        "Server reageert niet",
                                        "Onvoldoende geheugen",
                                        "Onvolledige pagina",
                                        "Afgebroken"};
  if (error == 8) {
    show(UI_MISSING);
    platform_write_page(11, 12, number);
    return;
  }
  compose(error == 5 ? UI_HTTP : error == 1 ? UI_OFFLINE : UI_ERROR);
  if (error != 0x81 && error != 1 && error != 5) {
    memset(CELL(3, 3), ' ', 37);
    memcpy(CELL(3, 3), "Pagina niet beschikbaar", 23);
    const char *reason = reasons[error < 16 ? error : 0];
    uint8_t length = strlen(reason);
    memset(CELL(11, 0), ' ', 40);
    memcpy(CELL(11, (40 - length) / 2), reason, length);
  }
  PRESENT();
  platform_write_text(14, 5, "\006Pagina 000      Foutcode 00");
  platform_write_page(14, 13, number);
  platform_write_hex(14, 31, error);
  if (session.version >= 7 && error > 1 && error < 16) {
    platform_write_text(15, 5, "\006HTTP 000   LWIP 00   NET 00");
    platform_write_page(15, 11, metadata[19] + ((uint16_t)metadata[20] << 8));
    platform_write_hex(15, 22, metadata[18]);
    platform_write_hex(15, 31, metadata[17]);
  }
}

/**
 * @brief Composite header overlays without destroying the provider header.
 */
static void redraw(void) {
  if (error) {
    failure();
    return;
  }
  platform_render_page(page, frame, reveal);
  if (clock_data[7]) {
    frame[0] = 3;
    platform_format_clock(clock_data, frame + 1);
  }
  if (automatic) frame[35] = 'V';
  if (paused) frame[39] = 'A';
  PRESENT();
}

/**
 * @brief Clear the entry field and wait for one or two subpage digits.
 * @return The subpage, or NONE if STOP cancelled the prompt.
 */
static uint8_t subpage(void) {
  uint8_t k, value = NONE;
  platform_write_text(0, 36, "S:  ");
  for (;;) {
    k = key();
    if (k == P2000T_KEY_STOP) return NONE;
    if (k == 13 && value != NONE) return value;
    if (k < '0' || k > '9') continue;
    if (value != NONE) return value * 10 + k - '0';
    platform_write_bytes(0, 38, &k, 1);
    value = k - '0';
  }
}

/**
 * @brief Decode a little-endian previous or next link.
 * @param[in] index Offset of the low byte.
 * @return Linked page number or zero.
 */
static uint16_t link_at(uint8_t index) {
  return metadata[index] + ((uint16_t)metadata[index + 1] << 8);
}

/**
 * @brief Select a new whole page, resetting any subpage hold.
 * @param[in] target Page number.
 */
static void select_page(uint16_t target) {
  number = target;
  sub = cycling = paused = digits = 0;
}

uint8_t viewer(uint8_t source, uint8_t autostart) {
  uint8_t k, status, err, timed = 0, retry = 0;
  uint8_t saved[40];
  uint16_t target;
  uint8_t input[3];
  memset(metadata, 0, sizeof(metadata));
  memset(clock_data, 0, sizeof(clock_data));
  select_page(100);
  automatic = autostart;
  reveal = error = 0;
  show(UI_LOADING);
  for (;;) {
    platform_read_bytes(0, 0, saved, 40);
    /* The spinner replaces four cells and switches back to alpha mode.
       Hide any following mosaic run until the new page arrives. */
    for (k = 4; k;) {
      status = saved[--k];
      if (status >= 1 && status <= 7) break;
      if (status >= 17 && status <= 23) {
        platform_clear_line(0);
        break;
      }
    }
    err = download(source);
    deadline = platform_clock() + 500;
    retry = 0;
    if (!err) {
      error = 0;
      if (metadata[4] || sub) cycling = 1;
      set_clock();
      redraw();
    } else if (timed && number != 100 && automatic) {
      if (err >= 5 && err <= 8 && ++number == 900) number = 100;
      retry = 1;
      platform_write_bytes(0, 0, saved, 40);
    } else if (timed && !automatic) {
      metadata[4] = cycling = 0;
      platform_write_bytes(0, 0, saved, 40);
    } else {
      error = err;
      automatic = cycling = metadata[4] = 0;
      failure();
    }
    timed = 0;
    for (;;) {
      clock_update();
      status = platform_key_status();
      if (status == 2) return 0;
      if (!status) {
        if (digits || paused || (!automatic && !cycling) ||
            (int16_t)(platform_clock() - deadline) < 0)
          continue;
        timed = 1;
        if (!retry && metadata[4] && (!automatic || metadata[4] > sub))
          sub = metadata[4];
        else if (automatic) {
          target = retry ? number : link_at(15);
          select_page(target ? target : 100);
        } else
          sub = cycling = 0;
        break;
      }
      k = key();
      if (k == P2000T_KEY_STOP) return 0;
      if (k == 'w') return 1;
      if (k == 'i' || k == P2000T_KEY_START) {
        select_page(100);
        break;
      }
      if (k >= '0' && k <= '9') {
        if (!digits) {
          if (k == '0' || k == '9') continue;
          platform_write_text(0, 36, "    ");
        }
        platform_write_bytes(0, 36 + digits, &k, 1);
        input[digits++] = k - '0';
        if (digits == 3) {
          target = input[0] * 10 + input[1];
          select_page(target * 10 + input[2]);
          break;
        }
        continue;
      }
      if (k == 8 && digits) {
        --digits;
        platform_write_text(0, 36 + digits, " ");
        if (!digits) redraw();
        continue;
      }
      if (k == 'p' || k == 'n' || k == P2000T_KEY_LEFT ||
          k == P2000T_KEY_RIGHT) {
        target = link_at(k == 'p' || k == P2000T_KEY_LEFT ? 13 : 15);
        if (target) {
          select_page(target);
          break;
        }
        continue;
      }
      if (k == 's' || k == '<' || k == '>') {
        digits = 0;
        if (k == 's') {
          k = subpage();
          if (k == NONE) {
            redraw();
            continue;
          }
          sub = k;
        } else if (k == '<' && sub)
          --sub;
        else if (k == '>' && (metadata[4] || sub))
          sub = metadata[4];
        else
          continue;
        paused = 1;
        cycling = 0;
        break;
      }
      if (k == 'h')
        help();
      else if (k == 'v')
        automatic ^= 1;
      else if (k == 'a' || k == 'l')
        paused ^= 1;
      else if ((k == 'r' || k == '?') && !error) {
        reveal ^= 1;
        if (!digits) {
          platform_commit_reveal(page, reveal);
          continue;
        }
      } else
        continue;
      deadline = platform_clock() + 500;
      digits = 0;
      redraw();
    }
  }
}
