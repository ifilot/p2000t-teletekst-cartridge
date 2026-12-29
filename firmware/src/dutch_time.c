/**
 * @file dutch_time.c
 * @brief Convert UTC timestamps using the current CET/CEST transition rules.
 */
#include "dutch_time.h"

#include <string.h>

bool dutch_time_components(uint32_t unix_time, uint8_t result[7]) {
    if (unix_time == 0u) {
        memset(result, 0, 7u);
        return false;
    }
    const uint32_t days = unix_time / 86400u;
    uint32_t first_day = 0u;
    unsigned year = 1970u;
    while (true) {
        const bool leap = (year % 4u == 0u && year % 100u != 0u) ||
                          year % 400u == 0u;
        const uint32_t year_days = leap ? 366u : 365u;
        if (days < first_day + year_days) {
            break;
        }
        first_day += year_days;
        ++year;
    }
    const bool leap = (year % 4u == 0u && year % 100u != 0u) ||
                      year % 400u == 0u;
    // Sunday is zero; Unix day zero (1970-01-01) was Thursday.
    const uint32_t march_31 = first_day + 31u + 28u + (leap ? 1u : 0u) + 30u;
    const uint32_t october_31 = first_day + 303u + (leap ? 1u : 0u);
    const uint32_t dst_start_day = march_31 - ((march_31 + 4u) % 7u);
    const uint32_t dst_end_day = october_31 - ((october_31 + 4u) % 7u);
    const uint32_t dst_start = dst_start_day * 86400u + 3600u;
    const uint32_t dst_end = dst_end_day * 86400u + 3600u;
    const uint32_t offset = 3600u +
        (unix_time >= dst_start && unix_time < dst_end ? 3600u : 0u);
    const uint32_t local_time = unix_time + offset;
    const uint32_t local_days = local_time / 86400u;
    const uint32_t day_seconds = local_time % 86400u;
    first_day = 0u;
    year = 1970u;
    while (true) {
        const bool local_leap =
            (year % 4u == 0u && year % 100u != 0u) || year % 400u == 0u;
        const uint32_t year_days = local_leap ? 366u : 365u;
        if (local_days < first_day + year_days) {
            break;
        }
        first_day += year_days;
        ++year;
    }
    const bool local_leap =
        (year % 4u == 0u && year % 100u != 0u) || year % 400u == 0u;
    static const uint8_t month_days[12] = {
        31u, 28u, 31u, 30u, 31u, 30u, 31u, 31u, 30u, 31u, 30u, 31u
    };
    uint32_t day_of_year = local_days - first_day;
    unsigned month = 0u;
    while (month < 11u) {
        uint32_t days_in_month = month_days[month];
        if (month == 1u && local_leap) {
            ++days_in_month;
        }
        if (day_of_year < days_in_month) {
            break;
        }
        day_of_year -= days_in_month;
        ++month;
    }
    result[0] = (uint8_t)(day_seconds / 3600u);
    result[1] = (uint8_t)((day_seconds / 60u) % 60u);
    result[2] = (uint8_t)(day_seconds % 60u);
    result[3] = (uint8_t)(day_of_year + 1u);
    result[4] = (uint8_t)(month + 1u);
    result[5] = (uint8_t)(year - 2000u);
    // Sunday is zero; Unix day zero (1970-01-01) was Thursday.
    result[6] = (uint8_t)((local_days + 4u) % 7u);
    return true;
}
