/**
 * @file version.h
 * @brief Firmware version identifiers and release-tag parsing.
 */
#ifndef P2WP_FIRMWARE_VERSION_H
#define P2WP_FIRMWARE_VERSION_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

// Firmware release version. Keep this independent from P2WP_VERSION, which
// identifies the wire-protocol revision.
#define P2WP_FIRMWARE_VERSION_MAJOR 0u
#define P2WP_FIRMWARE_VERSION_MINOR 6u
#define P2WP_FIRMWARE_VERSION_PATCH 0u
#define P2WP_FIRMWARE_VERSION_STRING "v0.6.0"

typedef struct {
    uint8_t major;
    uint8_t minor;
    uint8_t patch;
} p2wp_release_version_t;

/**
 * @brief Extract a three-component tag_name from a GitHub release response.
 *
 * Accepts an optional v/V prefix and decimal components from 0 through 255.
 * Searches bounded bytes for the field; does not validate the full JSON body.
 *
 * @param[in] json Response bytes; no terminating NUL is required.
 * @param[in] length Number of bytes available in @p json.
 * @param[out] version Parsed version, written only on success.
 * @return true for a supported tag; false for invalid input or a missing tag.
 */
bool p2wp_parse_latest_release(
    const char *json,
    size_t length,
    p2wp_release_version_t *version
);

#endif
