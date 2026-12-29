# HTTP recovery regression tests

Run from the repository root with a checked-out Pico SDK:

```sh
PICO_SDK_PATH=/path/to/pico-sdk make -C firmware/tests http-test
```

Run `make -C firmware/tests activity-test` with the same SDK to check the
network LEDs. This exercises independent RX/TX pulse expiry, pulse extension,
startup outputs, packet forwarding, and failed transmission handling against
the SDK's network interface types with a deterministic clock and GPIO adapter.

The test includes the production Pico entry point to exercise its private
fetch handlers without exposing a test API. It compiles the SDK's actual lwIP
HTTP client, ALTCP dispatch, allocation and pbuf code, and the firmware's page
decoder. Only Pico hardware, DNS delivery, TCP events and TLS setup are host
adapters. TLS tests check configuration ownership, not encryption or certificate
validation. Unused radio and mailbox code is removed by the linker.

The tests cover correcting port 8082 to 8080 after a connection timeout,
connection refusal or synchronous startup failure, and retrying after DNS
timeout or failure. Expired DNS replies are delivered while the new request is
resolving, connecting and complete. Every successful retry passes an HTTP 200
response through the real HTTP parser and page decoder. HTTP and HTTPS cases
check connection/configuration cleanup and retain the original Host header.

They also cover exclusive version-check ownership through deferred TLS cleanup,
including disconnected, allocation and synchronous startup failures; URL and
auto-start save failures, busy reads and explicit retries.

NTP tests cover DNS generations, expiry in callbacks, disconnect/reconnect,
failed sends, wrong peers/ports, truncated and chained buffers, unsynchronized
or invalid server headers, mismatched originate tokens, and duplicate replies.
Invalid replies leave the current transaction pending; only a valid matching
reply publishes the clock.

AddressSanitizer and UndefinedBehaviorSanitizer detect invalid memory access.
In environments where LeakSanitizer cannot inspect the process, run with
`ASAN_OPTIONS=detect_leaks=0`; the tests also count TCP and TLS allocations.
The firmware CI job runs these tests against its pinned Pico SDK.

Dutch clock transition fixtures run in the SDK-independent portable suite:
`make -C firmware/tests test`. Calendar conversion is tested directly through
`dutch_time.h`, without the network or Pico hardware adapters.

The portable `test` target also compiles the actual cartridge client from
`src/p2wp.c` and connects its byte transport to the production firmware parser
and dispatcher. It checks negotiation for revisions 2-8, escaped 240-byte echo
payloads, device information, all four full row chunks, and renegotiation.
