#include "network_activity.h"

#include <stdbool.h>
#include "hardware/gpio.h"
#include "lwip/netif.h"
#include "pico/time.h"

enum {
    GPIO_NETWORK_RX_LED = 27,
    GPIO_NETWORK_TX_LED = 28,
    NETWORK_ACTIVITY_PULSE_MS = 75,
};

static netif_input_fn station_input;
static netif_linkoutput_fn station_output;
static bool rx_active;
static bool tx_active;
static absolute_time_t rx_deadline;
static absolute_time_t tx_deadline;

/** Show incoming Ethernet frames before lwIP consumes their buffers. */
static err_t activity_input(struct pbuf *packet, struct netif *interface) {
    rx_active = true;
    rx_deadline = make_timeout_time_ms(NETWORK_ACTIVITY_PULSE_MS);
    gpio_put(GPIO_NETWORK_RX_LED, true);
    return station_input(packet, interface);
}

/** Show only frames successfully accepted by the Wi-Fi driver. */
static err_t activity_output(struct netif *interface, struct pbuf *packet) {
    const err_t result = station_output(interface, packet);
    if (result == ERR_OK) {
        tx_active = true;
        tx_deadline = make_timeout_time_ms(NETWORK_ACTIVITY_PULSE_MS);
        gpio_put(GPIO_NETWORK_TX_LED, true);
    }
    return result;
}

void network_activity_init(void) {
    gpio_init(GPIO_NETWORK_RX_LED);
    gpio_put(GPIO_NETWORK_RX_LED, false);
    gpio_set_dir(GPIO_NETWORK_RX_LED, GPIO_OUT);
    gpio_init(GPIO_NETWORK_TX_LED);
    gpio_put(GPIO_NETWORK_TX_LED, false);
    gpio_set_dir(GPIO_NETWORK_TX_LED, GPIO_OUT);
    rx_active = false;
    tx_active = false;
}

void network_activity_attach(struct netif *interface) {
    station_input = interface->input;
    station_output = interface->linkoutput;
    interface->input = activity_input;
    interface->linkoutput = activity_output;
}

void network_activity_service(void) {
    if (rx_active && time_reached(rx_deadline)) {
        gpio_put(GPIO_NETWORK_RX_LED, false);
        rx_active = false;
    }
    if (tx_active && time_reached(tx_deadline)) {
        gpio_put(GPIO_NETWORK_TX_LED, false);
        tx_active = false;
    }
}
