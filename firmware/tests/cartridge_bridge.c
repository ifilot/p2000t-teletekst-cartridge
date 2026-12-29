/**
 * @file cartridge_bridge.c
 * @brief Connect the production cartridge byte transport to the firmware core.
 */
#include "firmware_core.h"
#include "teletekst.h"

static p2wp_firmware_core_t core;
static p2wp_parser_t parser;
static uint8_t encoded[P2WP_MAX_ENCODED];
static size_t length;
static size_t position;

static uint8_t capabilities(void *context) {
    (void)context;
    return 0x3fu;
}

static uint8_t rows(void *context, const p2wp_frame_t *request,
                    p2wp_frame_t *response) {
    (void)context;
    response->payload_length = TELETEKST_COLUMNS * P2WP_TELETEKST_ROWS_PER_CHUNK;
    for (size_t i = 0u; i < response->payload_length; ++i) {
        response->payload[i] = (uint8_t)(request->payload[0] *
                                        response->payload_length + i);
    }
    return P2WP_FIRMWARE_COMMAND_OK;
}

void cartridge_bridge_init(uint8_t maximum_version) {
    static const p2wp_firmware_operations_t operations = {
        .capabilities = capabilities,
        .teletekst_fetch_rows = rows,
    };
    p2wp_firmware_core_init(&core, &operations, NULL, P2WP_HARDWARE_PICO_W);
    p2wp_firmware_core_set_protocol_range(&core, 2u, maximum_version);
    p2wp_parser_init(&parser);
    length = position = 0u;
}

void platform_link_send(uint8_t byte) {
    p2wp_frame_t request, response;
    if (p2wp_parser_feed(&parser, byte, &request) == P2WP_PARSE_FRAME) {
        position = 0u;
        length = p2wp_firmware_core_handle(&core, &request, &response)
            ? p2wp_encode(&response, encoded, sizeof(encoded)) : 0u;
    }
}

uint8_t platform_link_status(void) {
    return 2u | (position < length ? 1u : 0u);
}

uint8_t platform_link_receive(void) {
    return position < length ? encoded[position++] : 0xffu;
}

uint16_t platform_clock(void) {
    static uint16_t ticks;
    return ticks++;
}
