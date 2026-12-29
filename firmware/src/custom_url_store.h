/**
 * @file custom_url_store.h
 * @brief Flash persistence contracts for URL and auto-start settings.
 */
#ifndef P2WP_CUSTOM_URL_STORE_H
#define P2WP_CUSTOM_URL_STORE_H

#include <stddef.h>
#include <stdint.h>

#include "custom_endpoint.h"

// URL and auto-start settings share the penultimate flash sector. Serialize
// access; writes use shared scratch storage on core 0 and flash_safe_execute().
// A running second core must participate in the SDK flash-safe protocol.
// Erase/program is not power-loss atomic; interrupted writes may lose both fields.

typedef enum {
    CUSTOM_URL_STORE_OK = 0,
    CUSTOM_URL_STORE_NOT_FOUND = 1,
    CUSTOM_URL_STORE_CORRUPT = 2,
    CUSTOM_URL_STORE_FAILED = 3,
    CUSTOM_URL_STORE_INVALID_DATA = 4,
    CUSTOM_URL_STORE_UNCHANGED = 5,
} custom_url_store_result_t;

/**
 * @brief Load the last persisted custom Teletekst URL.
 *
 * @param[out] url Destination for a NUL-terminated URL; cleared on storage error.
 * @param[out] url_length URL byte count excluding NUL; cleared on storage error.
 * @return OK on success, NOT_FOUND for no URL, CORRUPT for an invalid record,
 * FAILED if the region overlaps firmware, or INVALID_DATA for null arguments.
 */
custom_url_store_result_t custom_url_store_load(
    char url[CUSTOM_ENDPOINT_URL_MAX + 1u],
    uint8_t *url_length
);

/**
 * @brief Store a custom URL, retaining auto-start from any valid existing record.
 *
 * CUSTOM_URL_STORE_UNCHANGED guarantees that no erase/program cycle occurred.
 *
 * @param[in] url Non-null URL bytes; no terminating NUL is required.
 * @param[in] url_length Number of bytes, 1 through CUSTOM_ENDPOINT_URL_MAX.
 * @return OK or UNCHANGED on success, INVALID_DATA for invalid input, or FAILED
 * for an unavailable region or flash-safe execution failure.
 */
custom_url_store_result_t custom_url_store_save(
    const char *url,
    size_t url_length
);

/**
 * @brief Load the persisted auto-start menu source.
 *
 * @param[out] auto_start_source Source 0-3, or 0xff for disabled. Initialized to
 * 0xff even for missing/corrupt records; null arguments return INVALID_DATA.
 * @return OK for a valid record (legacy records disable auto-start), otherwise
 * NOT_FOUND, CORRUPT, FAILED, or INVALID_DATA.
 */
custom_url_store_result_t custom_url_store_settings_load(
    uint8_t *auto_start_source
);

/**
 * @brief Persist an auto-start source, retaining the URL from a valid record.
 *
 * @param[in] auto_start_source Menu source 0-3, or 0xff to disable auto-start.
 * @return OK or UNCHANGED on success, INVALID_DATA for an invalid source, or
 * FAILED for an unavailable region or flash-safe execution failure.
 */
custom_url_store_result_t custom_url_store_settings_save(
    uint8_t auto_start_source
);

#endif
