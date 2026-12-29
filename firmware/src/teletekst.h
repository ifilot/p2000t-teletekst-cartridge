/**
 * @file teletekst.h
 * @brief Bounded Teletekst decoders and navigation outputs.
 */
#ifndef P2WP_TELETEKST_H
#define P2WP_TELETEKST_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define TELETEKST_COLUMNS 40u
#define TELETEKST_SOURCE_ROWS 25u
#define TELETEKST_DISPLAY_ROWS 24u
#define TELETEKST_HTTP_BODY_MAX 16384u
#define TELETEKST_SCREEN_SIZE \
    (TELETEKST_COLUMNS * TELETEKST_DISPLAY_ROWS)

typedef enum {
    TELETEKST_DECODE_OK = 0,
    TELETEKST_DECODE_INVALID_ARGUMENT,
    TELETEKST_DECODE_INVALID_NEXT_SUBPAGE,
    TELETEKST_DECODE_INVALID_BINARY_DISPLAY,
    TELETEKST_DECODE_INVALID_CONTENT,
    TELETEKST_DECODE_UNREPRESENTABLE_ROW,
} teletekst_decode_result_t;

typedef struct {
    uint8_t next_subpage;
    uint16_t previous_page;
    uint16_t next_page;
} teletekst_metadata_t;

// All decoder entry points share static scratch buffers: serialize calls across
// these APIs, even with distinct output buffers. Screens may be partially
// written on failure; navigation outputs are published only on success.

/**
 * @brief Decode NOS JSON or PetsciiProxy raw Teletext and navigation metadata.
 *
 * `prevPage` and `nextPage` are optional. Missing or empty values become zero.
 * The legacy `nextSubPage` field remains required for JSON API compatibility.
 * PetsciiProxy uses optional pn= navigation lines and exactly 1000 raw bytes
 * between <pre> and </pre>; its final Fastext row is omitted.
 *
 * @param[in] json Bounded JSON or PetsciiProxy bytes; no NUL is required.
 * @param[in] json_length Number of response bytes in @p json.
 * @param[in] requested_page Page number, 100 through 899.
 * @param[out] screen Non-null destination for TELETEKST_SCREEN_SIZE bytes.
 * @param[out] metadata Non-null navigation destination, written on success.
 * @return true when a valid screen and navigation metadata were produced.
 */
bool teletekst_decode_json(
    const char *json,
    size_t json_length,
    uint16_t requested_page,
    uint8_t screen[TELETEKST_SCREEN_SIZE],
    teletekst_metadata_t *metadata
);

/**
 * @brief Convert a Teletekst JSON response into SAA5050 display bytes.
 *
 * A valid 960-byte base64 `binaryDisplay` field is preferred; a malformed one
 * is rejected. If it is absent, the NOS HTML-like `content` field is parsed
 * and compiled. Source row 25 contains
 * Fastext prompts and is intentionally omitted from the 24-row display.
 *
 * @param[in] json JSON response bytes; no terminating NUL is required.
 * @param[in] json_length Number of response bytes in @p json.
 * @param[in] requested_page Page number, 100 through 899.
 * @param[out] screen Destination for exactly TELETEKST_SCREEN_SIZE bytes.
 * @param[out] next_subpage Non-null destination, written only on success;
 * receives zero when no next subpage is advertised.
 * @return true when the response is valid and a screen was produced.
 */
bool teletekst_decode_nos_json(
    const char *json,
    size_t json_length,
    uint16_t requested_page,
    uint8_t screen[TELETEKST_SCREEN_SIZE],
    uint8_t *next_subpage
);

/**
 * @brief Decode a response and report the stage responsible for a failure.
 *
 * This is the diagnostic form used by host replay tools. It executes the same
 * decoding path as teletekst_decode_nos_json().
 *
 * @param[in] json JSON response bytes; no terminating NUL is required.
 * @param[in] json_length Number of response bytes in @p json.
 * @param[in] requested_page Page number, 100 through 899.
 * @param[out] screen Destination for exactly TELETEKST_SCREEN_SIZE bytes.
 * @param[out] next_subpage Non-null destination, written only on success.
 * @param[out] failed_row Optional destination (may be NULL) for the one-based
 * unrepresentable row, or zero for all other results.
 * @return Detailed decoder result.
 */
teletekst_decode_result_t teletekst_decode_nos_json_diagnostic(
    const char *json,
    size_t json_length,
    uint16_t requested_page,
    uint8_t screen[TELETEKST_SCREEN_SIZE],
    uint8_t *next_subpage,
    uint8_t *failed_row
);

#endif
