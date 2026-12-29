/**
 * @file network_activity.h
 * @brief Core-0 network activity LED lifecycle.
 */
#ifndef P2WP_NETWORK_ACTIVITY_H
#define P2WP_NETWORK_ACTIVITY_H

struct netif;

/**
 * @brief Initialize active-high green RX (GPIO27) and red TX (GPIO28), both off.
 *
 * Call once at startup before attaching the station interface.
 */
void network_activity_init(void);

/**
 * @brief Observe packets on one borrowed station interface.
 *
 * Call exactly once on core 0 after initialization and enabling STA mode.
 * Replaces input/linkoutput callbacks while retaining their forwarding targets.
 * The interface and original callbacks must remain valid; there is no detach.
 * Subsequent callbacks and service calls must all run on core 0.
 *
 * @param[in,out] interface Non-null live interface with valid packet callbacks.
 */
void network_activity_attach(struct netif *interface);

/**
 * @brief Turn off expired 75 ms pulses from the core-0 network polling loop.
 *
 * Packets extend their direction's pulse; sustained traffic can keep it lit.
 * Expiration occurs on the next service call, without blocking transfers.
 */
void network_activity_service(void);

#endif
