/**
 * @file firmware_core.h
 * @brief Portable command dispatch, negotiation, and retry state.
 */
#ifndef P2WP_FIRMWARE_CORE_H
#define P2WP_FIRMWARE_CORE_H

#include "p2wp.h"

#include <stdbool.h>
#include <stdint.h>

/** Zero denotes a successful platform command; other values are P2WP errors. */
#define P2WP_FIRMWARE_COMMAND_OK 0u

typedef uint8_t (*p2wp_firmware_command_fn)(
    void *context,
    const p2wp_frame_t *request,
    p2wp_frame_t *response
);

/**
 * Platform operations used by the portable production command processor.
 *
 * The core validates command-independent framing and each command's public
 * payload shape before invoking these functions. Implementations perform only
 * the platform state transition or snapshot and populate a successful response.
 * Callbacks run synchronously in the caller's context. Command callbacks return
 * zero on success or a P2WP error and keep payloads within P2WP_MAX_PAYLOAD.
 */
typedef struct {
    uint8_t (*capabilities)(void *context);
    p2wp_firmware_command_fn version_check_start;
    p2wp_firmware_command_fn version_check_status;
    p2wp_firmware_command_fn wifi_scan_start;
    p2wp_firmware_command_fn wifi_scan_status;
    p2wp_firmware_command_fn wifi_scan_result;
    p2wp_firmware_command_fn wifi_connect;
    p2wp_firmware_command_fn wifi_status;
    p2wp_firmware_command_fn wifi_profile_status;
    p2wp_firmware_command_fn wifi_profile_connect;
    p2wp_firmware_command_fn wifi_profile_save;
    p2wp_firmware_command_fn wifi_profile_delete;
    p2wp_firmware_command_fn teletekst_fetch_start;
    p2wp_firmware_command_fn teletekst_fetch_status;
    p2wp_firmware_command_fn teletekst_fetch_rows;
    p2wp_firmware_command_fn teletekst_custom_url_load;
    p2wp_firmware_command_fn teletekst_custom_url_save;
    p2wp_firmware_command_fn teletekst_settings_load;
    p2wp_firmware_command_fn teletekst_settings_save;
    void (*clear_sensitive)(void *context);
} p2wp_firmware_operations_t;

/** Portable session and retry state shared by Pico firmware and emulator. */
typedef struct {
    const p2wp_firmware_operations_t *operations;
    void *platform_context;
    uint8_t hardware_model;
    uint8_t protocol_minimum;
    uint8_t protocol_maximum;
    uint8_t session_version;
    uint16_t payload_limit;
    bool session_valid;
    bool cached_request_valid;
    uint8_t cached_request_type;
    uint8_t cached_request_sequence;
    uint16_t cached_request_identity;
    p2wp_frame_t cached_response;
} p2wp_firmware_core_t;

/**
 * @brief Initialize negotiation and retry state for one firmware instance.
 *
 * Calls on an instance must be serialized; the core provides no locking.
 *
 * @param[out] core Non-null processor to initialize.
 * @param[in] operations Borrowed callback table, or NULL for built-in commands.
 * Missing callbacks are permitted. The table must outlive use of the core.
 * @param[in] platform_context Borrowed callback context, which may be NULL and
 * must remain valid for callbacks that use it.
 * @param[in] hardware_model Hardware identifier returned by DEVICE_INFO.
 */
void p2wp_firmware_core_init(
    p2wp_firmware_core_t *core,
    const p2wp_firmware_operations_t *operations,
    void *platform_context,
    uint8_t hardware_model
);

/**
 * @brief Reset negotiation and retry state, retaining platform configuration.
 *
 * @param[in,out] core Non-null initialized processor; calls must be serialized.
 */
void p2wp_firmware_core_reset(p2wp_firmware_core_t *core);

/**
 * @brief Override protocol support and reset negotiation and retry state.
 *
 * Used primarily for compatibility simulation. An inverted range cannot
 * negotiate a session.
 *
 * @param[in,out] core Non-null initialized processor; calls must be serialized.
 * @param[in] minimum Lowest supported protocol revision.
 * @param[in] maximum Highest supported protocol revision.
 */
void p2wp_firmware_core_set_protocol_range(
    p2wp_firmware_core_t *core,
    uint8_t minimum,
    uint8_t maximum
);

/**
 * @brief Process one decoded request using the production dispatcher.
 *
 * Oversized requests are silently discarded before dispatch or retry lookup.
 * Password bytes in recognized sensitive requests are erased on every path.
 * Calls on the same core must be serialized. The caller must supply a bounded,
 * decoded frame; framing and CRC validation belong to the streaming parser.
 *
 * @param[in,out] core Non-null initialized processor and retry cache.
 * @param[in,out] request Non-null frame with payload_length <= P2WP_MAX_PAYLOAD;
 * recognized password bytes are erased even on rejected requests.
 * @param[out] response Non-null response storage, distinct from request.
 * @return true when response must be transmitted; false for a discarded frame.
 */
bool p2wp_firmware_core_handle(
    p2wp_firmware_core_t *core,
    p2wp_frame_t *request,
    p2wp_frame_t *response
);

#endif
