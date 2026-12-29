/**
 * @file app.h
 * @brief Single-session cartridge state shared by the foreground workflows.
 * SPDX-License-Identifier: GPL-3.0-only
 */
#ifndef PORT1_APP_H
#define PORT1_APP_H
#include "p2wp.h"
#include "platform.h"

enum { NOS = 0, CUSTOM = 2, ARCHIVE = 3, INTERNATIONAL = 4, NONE = 255 };
/** Negotiated port session. */
extern p2wp_session_t session;
/** Last transaction. Its payload expires on the next request. */
extern p2wp_response_t reply;
/**
 * @brief Issue one foreground command.
 * @param[in] type P2WP opcode.
 * @param[in] data Request bytes or null for an empty request.
 * @param[in] size Request length.
 * @return True when the command succeeded.
 */
uint8_t command(uint8_t type, const uint8_t *data, uint8_t size);
/**
 * @brief Poll with an empty request and enforce the exact response size.
 * @param[in] type Opcode.
 * @param[in] size Expected byte count.
 * @return True for a well-formed response.
 */
uint8_t query(uint8_t type, uint8_t size);
/**
 * @brief Connect to Wi-Fi or return to an existing session.
 * @param[in] startup Try a saved profile on the first connection.
 */
void wifi(uint8_t startup);
/**
 * @brief Select an available source and enter the page viewer.
 * @param[in] automatic Honor a saved choice after opening timeout.
 */
void sources(uint8_t automatic);
/**
 * @brief Fetch a catalogue group using the normal page protocol.
 * @param[in] group Zero-based list number.
 * @return Packed screen or null on failure.
 */
const uint8_t *catalogue(uint8_t group);
/**
 * @brief Run the page viewer until STOP or Wi-Fi reconfiguration.
 * @param[in] source Wire provider ID.
 * @param[in] automatic Start automatic navigation.
 * @return True to change networks.
 */
uint8_t viewer(uint8_t source, uint8_t automatic);
/** FETCH_START, with a persistent suffix for custom URL or channel. */
extern uint8_t request_data[101];
#endif
