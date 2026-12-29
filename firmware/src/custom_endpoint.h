/**
 * @file custom_endpoint.h
 * @brief Bounded provider URL parsing and catalogue rendering.
 */
#ifndef P2WP_CUSTOM_ENDPOINT_H
#define P2WP_CUSTOM_ENDPOINT_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define CUSTOM_ENDPOINT_URL_MAX 96u
#define CUSTOM_ENDPOINT_HOST_MAX 63u
#define CUSTOM_ENDPOINT_BASE_PATH_MAX 63u
#define CUSTOM_ENDPOINT_REQUEST_PATH_MAX 96u

typedef struct {
    bool tls;
    char host[CUSTOM_ENDPOINT_HOST_MAX + 1u];
    uint16_t port;
    char base_path[CUSTOM_ENDPOINT_BASE_PATH_MAX + 1u];
} custom_endpoint_t;

/**
 * @brief Parse an HTTP(S) base URL without credentials, query, or fragment.
 *
 * Supports DNS names and IPv4, with optional port and base path; no IPv6.
 * Trailing path slashes are removed, except for a lone root slash.
 *
 * @param[in] url URL bytes; no terminating NUL is required.
 * @param[in] url_length Number of URL bytes, from 1 to CUSTOM_ENDPOINT_URL_MAX.
 * @param[out] endpoint Parsed values, written only on success.
 * @return true on success; false for null arguments or unsupported URL syntax.
 */
bool custom_endpoint_parse(
    const char *url,
    size_t url_length,
    custom_endpoint_t *endpoint
);

/**
 * @brief Build a provider page path from a parsed endpoint.
 *
 * Appends /json/PAGE[-SUBPAGE], or /PAGE-SUBPAGE to a petsciiproxy.nl channel
 * base path. The generic route omits the subpage suffix when it is zero.
 *
 * @param[in] endpoint Non-null endpoint produced by custom_endpoint_parse().
 * @param[in] page Page number, 100 through 899.
 * @param[in] subpage Subpage number, 0 through 99.
 * @param[out] path Destination, possibly truncated when capacity is too small.
 * @param[in] capacity Destination size including the terminating NUL.
 * @return true when the complete path fits; false for invalid input or capacity.
 */
bool custom_endpoint_page_path(
    const custom_endpoint_t *endpoint,
    uint16_t page,
    uint8_t subpage,
    char *path,
    size_t capacity
);

#define PETSCII_CHANNEL_COUNT 35u
#define PETSCII_CATALOGUE 0xffu

/**
 * @brief Resolve a predefined PetsciiProxy channel's base URL.
 *
 * @param[in] channel Stable P2WP/8 index below PETSCII_CHANNEL_COUNT.
 * @param[out] url Destination, possibly truncated on insufficient capacity.
 * @param[in] capacity Destination size including the terminating NUL.
 * @return true when the complete URL fits; false for invalid input or capacity.
 */
bool petscii_channel_url(uint8_t channel, char *url, size_t capacity);

/**
 * @brief Render one of four catalogue screens for the P2000T.
 *
 * @param[in] group Zero-based catalogue group, 0 through 3.
 * @param[out] screen Non-null destination for 960 display bytes.
 * @return true on success; false for an invalid group or null screen.
 */
bool petscii_catalogue(uint8_t group, uint8_t screen[960]);

#endif
