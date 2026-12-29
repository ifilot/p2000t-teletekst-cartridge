/**
 * @file dutch_time.h
 * @brief Pure UTC-to-CET/CEST conversion for the cartridge clock.
 */
#ifndef P2WP_DUTCH_TIME_H
#define P2WP_DUTCH_TIME_H

#include <stdbool.h>
#include <stdint.h>

/**
 * @brief Convert a UTC timestamp to the protocol's seven local clock bytes.
 *
 * Uses the last Sundays of March and October at 01:00 UTC for CET/CEST.
 * These rules are applied uniformly; this is not a historical timezone database.
 * No hardware, shared state, or external timezone configuration is required.
 *
 * @param[in] unix_time Seconds since the Unix epoch; zero means unsynchronized.
 * @param[out] result Non-null seven-byte buffer: hour, minute, second, day,
 * month, year minus 2000 (converted to uint8_t), and weekday (Sunday is zero).
 * @return false for zero, clearing all result bytes; true otherwise.
 */
bool dutch_time_components(uint32_t unix_time, uint8_t result[7]);

#endif
