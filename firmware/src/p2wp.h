/**
 * @file p2wp.h
 * @brief P2WP wire framing and protocol identifiers.
 */
#ifndef P2WP_H
#define P2WP_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define P2WP_BOOTSTRAP_VERSION 2u
#define P2WP_MIN_VERSION 2u
#define P2WP_MAX_VERSION 8u
#define P2WP_VERSION P2WP_MAX_VERSION
#define P2WP_MAX_PAYLOAD 512u
#define P2WP_HEADER_SIZE 6u
#define P2WP_CRC_SIZE 2u
#define P2WP_MAX_BODY (P2WP_HEADER_SIZE + P2WP_MAX_PAYLOAD + P2WP_CRC_SIZE)
#define P2WP_MAX_ENCODED (2u + (2u * P2WP_MAX_BODY))

#define P2WP_DELIMITER 0x7eu
#define P2WP_ESCAPE 0x7du
#define P2WP_ESCAPE_XOR 0x20u

enum p2wp_flag {
    P2WP_FLAG_RESPONSE = 1u << 0,
    P2WP_FLAG_ERROR = 1u << 1,
    P2WP_FLAG_MORE = 1u << 2,
};

enum p2wp_type {
    P2WP_TYPE_HELLO = 0x01,
    P2WP_TYPE_ECHO = 0x02,
    P2WP_TYPE_LINK_STATS = 0x03,
    P2WP_TYPE_DEVICE_INFO = 0x04,
    P2WP_TYPE_VERSION_CHECK_START = 0x05,
    P2WP_TYPE_VERSION_CHECK_STATUS = 0x06,
    P2WP_TYPE_WIFI_SCAN_START = 0x10,
    P2WP_TYPE_WIFI_SCAN_STATUS = 0x11,
    P2WP_TYPE_WIFI_SCAN_RESULT = 0x12,
    P2WP_TYPE_WIFI_CONNECT = 0x13,
    P2WP_TYPE_WIFI_STATUS = 0x14,
    P2WP_TYPE_WIFI_PROFILE_STATUS = 0x20,
    P2WP_TYPE_WIFI_PROFILE_CONNECT = 0x21,
    P2WP_TYPE_WIFI_PROFILE_SAVE = 0x22,
    P2WP_TYPE_WIFI_PROFILE_DELETE = 0x23,
    P2WP_TYPE_TELETEKST_FETCH_START = 0x30,
    P2WP_TYPE_TELETEKST_FETCH_STATUS = 0x31,
    P2WP_TYPE_TELETEKST_FETCH_ROWS = 0x32,
    P2WP_TYPE_TELETEKST_CUSTOM_URL_LOAD = 0x33,
    P2WP_TYPE_TELETEKST_CUSTOM_URL_SAVE = 0x34,
    P2WP_TYPE_TELETEKST_SETTINGS_LOAD = 0x35,
    P2WP_TYPE_TELETEKST_SETTINGS_SAVE = 0x36,
};

#define P2WP_TELETEKST_AUTOSTART_DISABLED 0xffu
#define P2WP_TELETEKST_MENU_SOURCE_CUSTOM 0u
#define P2WP_TELETEKST_MENU_SOURCE_NOS 1u
#define P2WP_TELETEKST_MENU_SOURCE_P2000T 2u
#define P2WP_TELETEKST_MENU_SOURCE_ARCHIVE 3u
// Each FETCH_ROWS response carries this many complete 40-column display rows.
#define P2WP_TELETEKST_ROWS_PER_CHUNK 6u

enum p2wp_teletekst_source {
    P2WP_TELETEKST_SOURCE_NOS = 0,
    P2WP_TELETEKST_SOURCE_P2000T = 1,
    P2WP_TELETEKST_SOURCE_CUSTOM = 2,
    P2WP_TELETEKST_SOURCE_ARCHIVE = 3,
    P2WP_TELETEKST_SOURCE_INTERNATIONAL = 4,
};

/** Stable errors returned in TELETEKST_FETCH_STATUS. */
enum p2wp_teletekst_error {
    P2WP_TELETEKST_ERROR_NONE = 0,
    P2WP_TELETEKST_ERROR_NOT_CONNECTED = 1,
    P2WP_TELETEKST_ERROR_TLS_CONFIG = 2,
    P2WP_TELETEKST_ERROR_REQUEST_START = 3,
    P2WP_TELETEKST_ERROR_NETWORK = 4,
    P2WP_TELETEKST_ERROR_HTTP_STATUS = 5,
    P2WP_TELETEKST_ERROR_TOO_LARGE = 6,
    P2WP_TELETEKST_ERROR_INVALID_DATA = 7,
    P2WP_TELETEKST_ERROR_PAGE_NOT_FOUND = 8,
    P2WP_TELETEKST_ERROR_DNS = 9,
    P2WP_TELETEKST_ERROR_CONNECT = 10,
    P2WP_TELETEKST_ERROR_CONNECTION_CLOSED = 11,
    P2WP_TELETEKST_ERROR_TIMEOUT = 12,
    P2WP_TELETEKST_ERROR_OUT_OF_MEMORY = 13,
    P2WP_TELETEKST_ERROR_CONTENT_LENGTH = 14,
    P2WP_TELETEKST_ERROR_LOCAL_ABORT = 15,
};

enum p2wp_capability {
    P2WP_CAPABILITY_ECHO = 1u << 0,
    P2WP_CAPABILITY_WIFI = 1u << 1,
    P2WP_CAPABILITY_INTERNET = 1u << 2,
    P2WP_CAPABILITY_WIFI_PROFILE = 1u << 3,
    P2WP_CAPABILITY_DEVICE_INFO = 1u << 4,
    P2WP_CAPABILITY_VERSION_CHECK = 1u << 5,
};

enum p2wp_hardware_model {
    P2WP_HARDWARE_UNKNOWN = 0,
    P2WP_HARDWARE_PICO_W = 1,
    P2WP_HARDWARE_PICO_2_W = 2,
};

enum p2wp_version_check_state {
    P2WP_VERSION_CHECK_IDLE = 0,
    P2WP_VERSION_CHECK_RUNNING = 1,
    P2WP_VERSION_CHECK_COMPLETE = 2,
    P2WP_VERSION_CHECK_FAILED = 3,
};

enum p2wp_error_code {
    P2WP_ERROR_UNSUPPORTED_VERSION = 0x01,
    P2WP_ERROR_UNKNOWN_TYPE = 0x02,
    P2WP_ERROR_INVALID_PAYLOAD = 0x03,
    P2WP_ERROR_SEQUENCE_CONFLICT = 0x04,
    P2WP_ERROR_INTERNAL = 0x05,
    P2WP_ERROR_WIFI_UNAVAILABLE = 0x06,
    P2WP_ERROR_WIFI_BUSY = 0x07,
};

typedef struct {
    uint8_t version;
    uint8_t flags;
    uint8_t type;
    uint8_t sequence;
    uint16_t payload_length;
    uint8_t payload[P2WP_MAX_PAYLOAD];
} p2wp_frame_t;

typedef enum {
    P2WP_PARSE_NONE,
    P2WP_PARSE_FRAME,
    P2WP_PARSE_ERROR,
} p2wp_parse_result_t;

typedef struct {
    bool active;
    bool escaped;
    bool overflow;
    size_t length;
    uint8_t body[P2WP_MAX_BODY];
} p2wp_parser_t;

/**
 * @brief Calculate a CRC-16/CCITT-FALSE checksum.
 *
 * @param[in] data Bytes to include; must be readable for @p length bytes.
 * @param[in] length Number of bytes in @p data.
 * @return The 16-bit checksum using polynomial 0x1021 and initial value 0xffff.
 */
uint16_t p2wp_crc16(const uint8_t *data, size_t length);

/**
 * @brief Select the newest protocol revision shared by two ordered ranges.
 *
 * @param[in] host_minimum Lowest host revision.
 * @param[in] host_maximum Highest host revision.
 * @param[in] peripheral_minimum Lowest peripheral revision.
 * @param[in] peripheral_maximum Highest peripheral revision.
 * @return Selected revision, or zero for inverted or disjoint ranges.
 */
uint8_t p2wp_select_version(
    uint8_t host_minimum,
    uint8_t host_maximum,
    uint8_t peripheral_minimum,
    uint8_t peripheral_maximum
);

/**
 * @brief Calculate the identity used to recognize a retransmitted request.
 *
 * The identity covers the decoded header and payload, independently of the
 * escaping used by the wire representation.
 *
 * @param[in] frame Non-null decoded frame with payload_length <= P2WP_MAX_PAYLOAD.
 * @return CRC-based identity of the frame header and payload.
 */
uint16_t p2wp_frame_identity(const p2wp_frame_t *frame);

/**
 * @brief Reset a streaming P2WP parser.
 *
 * @param[out] parser Parser state to initialize.
 */
void p2wp_parser_init(p2wp_parser_t *parser);

/**
 * @brief Feed one encoded byte into a streaming P2WP parser.
 *
 * A frame or error is reported only when a closing delimiter is received.
 * Intermediate bytes return P2WP_PARSE_NONE.
 *
 * @param[in,out] parser Parser state retained between bytes.
 * @param[in] byte Next encoded wire byte.
 * @param[out] frame Destination for a successfully decoded frame.
 * @return Current parsing result.
 */
p2wp_parse_result_t p2wp_parser_feed(
    p2wp_parser_t *parser,
    uint8_t byte,
    p2wp_frame_t *frame
);

/**
 * @brief Encode a decoded frame into its escaped P2WP wire representation.
 *
 * @param[in] frame Frame header and payload to encode.
 * @param[out] output Destination for delimiters, escaped body, and CRC.
 * @param[in] capacity Number of bytes available in @p output.
 * @return Encoded byte count, or zero for invalid input or insufficient space.
 */
size_t p2wp_encode(
    const p2wp_frame_t *frame,
    uint8_t *output,
    size_t capacity
);

#endif
