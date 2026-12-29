/**
 * @file test_cartridge_client.c
 * @brief Exercise the unmodified cartridge client against production firmware.
 */
#include "../../src/p2wp.h"

#include <assert.h>
#include <stdio.h>
#include <string.h>

void cartridge_bridge_init(uint8_t maximum_version);

int main(void) {
    for (uint8_t version = 2u; version <= 8u; ++version) {
        cartridge_bridge_init(version);
        p2wp_session_t session;
        p2wp_response_t reply;
        assert(p2wp_hello(&session) == P2WP_OK);
        assert(session.version == version && session.receive_limit == 240u);
        uint8_t payload[240];
        for (unsigned i = 0u; i < sizeof(payload); ++i) payload[i] = (uint8_t)i;
        assert(p2wp_request(&session, P2WP_TYPE_ECHO, payload, sizeof(payload),
                            &reply) == P2WP_OK);
        assert(reply.payload_length == sizeof(payload));
        assert(memcmp(payload, reply.payload, sizeof(payload)) == 0);
        assert(p2wp_request(&session, P2WP_TYPE_DEVICE_INFO, NULL, 0u, &reply) == P2WP_OK);
        assert(reply.payload_length == 4u && reply.payload[0] == 1u);
        for (uint8_t chunk = 0u; chunk < 4u; ++chunk) {
            assert(p2wp_request(&session, P2WP_TYPE_TELETEKST_FETCH_ROWS,
                                &chunk, 1u, &reply) == P2WP_OK);
            assert(reply.payload_length == 240u);
            for (unsigned i = 0u; i < 240u; ++i)
                assert(reply.payload[i] == (uint8_t)(chunk * 240u + i));
        }
        // Bootstrap can re-establish a session after ordinary transactions.
        assert(p2wp_hello(&session) == P2WP_OK);
        assert(session.version == version && session.receive_limit == 240u);
    }
    puts("Production cartridge client / firmware interoperability tests passed");
}
