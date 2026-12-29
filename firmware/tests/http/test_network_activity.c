/** Exercise LED timing and transparent forwarding through the station hooks. */
#include "network_activity.h"
#include "test_platform.h"
#include "lwip/netif.h"
#include "lwip/pbuf.h"
#include <stdio.h>

int64_t test_now;
static bool levels[30];
static bool outputs[30];
static struct netif station;
static struct pbuf packet;
static unsigned received;
static unsigned transmitted;
static err_t output_result;

void gpio_init(uint gpio) { levels[gpio] = false; }
void gpio_put(uint gpio, bool value) { levels[gpio] = value; }
void gpio_set_dir(uint gpio, bool value) { outputs[gpio] = value; }

static err_t receive_packet(struct pbuf *p, struct netif *interface) {
    assert(p == &packet && interface == &station);
    ++received;
    return ERR_VAL;
}

static err_t send_packet(struct netif *interface, struct pbuf *p) {
    assert(p == &packet && interface == &station);
    ++transmitted;
    return output_result;
}

int main(void) {
    network_activity_init();
    assert(outputs[27] && outputs[28]);
    assert(!levels[27] && !levels[28]);
    station.input = receive_packet;
    station.linkoutput = send_packet;
    network_activity_attach(&station);

    assert(station.input(&packet, &station) == ERR_VAL);
    assert(received == 1 && levels[27] && !levels[28]);
    test_now = 50000;
    output_result = ERR_OK;
    assert(station.linkoutput(&station, &packet) == ERR_OK);
    assert(transmitted == 1 && levels[27] && levels[28]);
    test_now = 74999;
    network_activity_service();
    assert(levels[27] && levels[28]);
    test_now = 75000;
    network_activity_service();
    assert(!levels[27] && levels[28]);

    // More RX traffic extends its pulse independently of TX.
    assert(station.input(&packet, &station) == ERR_VAL);
    test_now = 100000;
    assert(station.input(&packet, &station) == ERR_VAL);
    test_now = 125000;
    network_activity_service();
    assert(levels[27] && !levels[28]);
    output_result = ERR_IF;
    assert(station.linkoutput(&station, &packet) == ERR_IF);
    assert(transmitted == 2 && !levels[28]);
    test_now = 150000;
    network_activity_service();
    assert(levels[27]);
    test_now = 175000;
    network_activity_service();
    assert(!levels[27] && !levels[28]);
    assert(received == 3);
    puts("Network activity LED tests passed");
}
