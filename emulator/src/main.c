#include "P2000.h"
#include "p2wp_device.h"
#include "page_backend.h"

#include <SDL.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { WIDTH = 40 * 6 * 3, HEIGHT = 24 * 10 * 3, FONT_BYTES = 2240 };
static SDL_Window *window;
static SDL_Renderer *renderer;
static SDL_Texture *texture;
static uint32_t pixels[HEIGHT][WIDTH];
static uint8_t font_data[FONT_BYTES];
static const uint32_t palette[8] = {0xff000000, 0xffff0000, 0xff00ff00,
                                    0xffffff00, 0xff0000ff, 0xffff00ff,
                                    0xff00ffff, 0xffffffff};
static int running = 1, headless = 0, auto_keys = 0, auto_source = 1;
static int auto_source_cycles;
static int auto_channel, auto_channel_page;
static const char *auto_custom_server;
static const char *auto_action;
static int auto_wait_opening;
static int auto_pause_frame = -1, auto_resume_frame = -1;
static int protocol_version = 0;
static int status_length = 0;
static int wifi_profile = 0;
static int wifi_security = 0;
static int wifi_connect_frames, wifi_result = 2;
static int wifi_password_visible = 0;
static const char *dump_path, *dump_frame_path, *dump_fetches_path, *dump_ram_path,
    *dump_pages_path, *dump_sources_path;
static const char *flash_path;
static int fail_page, fail_error;
static int fixture_repeats_next_subpage;
static int fetch_stall_after = -1;
static int firmware_fetch_timeout = 1;
static int clock_valid = 1;
static uint8_t queued_keys[16];
static size_t queued_head, queued_tail;

static void queue_monitor_key(int code) {
  if (queued_tail - queued_head < sizeof(queued_keys))
    queued_keys[queued_tail++ % sizeof(queued_keys)] = (uint8_t)code;
}

void PicoCard_Out(byte port, byte value) { p2wp_device_out(port, value); }
byte PicoCard_In(byte port) { return p2wp_device_in(port); }
void EmulatorControl_Out(byte port, byte value) {
  (void)value;
  if (port == 0xfc)
    queued_head = queued_tail = 0;
}
byte EmulatorControl_In(byte port) {
  if (port == 0xfd)
    return queued_head != queued_tail
               ? (queued_keys[queued_head % sizeof(queued_keys)] == 0x58 ? 3
                                                                         : 1)
               : 0;
  if (port == 0xfe && queued_head != queued_tail)
    return queued_keys[queued_head++ % sizeof(queued_keys)];
  return 0;
}
int InitMachine(void) { return 1; }
void TrashMachine(void) {}
void Sound(int v) { (void)v; }
void FlushSound(void) {}
void SyncEmulation(void) {}
void Pause(int ms) { SDL_Delay((unsigned)ms); }
char *GetResourcesPath(void) { return "."; }
char *GetDocumentsPath(void) { return "."; }
void ShowErrorMessage(const char *f, ...) { fprintf(stderr, "%s\n", f); }
int LoadFont(const char *name) {
  FILE *f = fopen(name, "rb");
  if (!f)
    return 0;
  int ok = fread(font_data, 1, sizeof(font_data), f) == sizeof(font_data);
  fclose(f);
  return ok;
}
void PutChar(int x, int y, int c, int fg, int bg, int dh) {
  if (x < 0 || x >= 40 || y < 0 || y >= 24 || c < 0 || c >= 224)
    return;
  for (int oy = 0; oy < 10; oy++) {
    int sy = dh == 1 ? oy / 2 : dh == 2 ? 5 + oy / 2 : oy;
    uint8_t bits = font_data[c * 10 + sy];
    for (int ox = 0; ox < 6; ox++) {
      uint32_t color = palette[(bits & (0x20 >> ox)) ? (fg & 7) : (bg & 7)];
      for (int yy = 0; yy < 3; yy++)
        for (int xx = 0; xx < 3; xx++)
          pixels[y * 30 + oy * 3 + yy][x * 18 + ox * 3 + xx] = color;
    }
  }
}
void PutImage(void) {
  if (headless)
    return;
  SDL_UpdateTexture(texture, NULL, pixels, WIDTH * 4);
  SDL_RenderClear(renderer);
  SDL_RenderCopy(renderer, texture, NULL, NULL);
  SDL_RenderPresent(renderer);
}

static int keycode(SDL_Keycode key) {
  if (key >= 'a' && key <= 'z') {
    static const uint8_t map[26] = {34, 29, 28, 12, 36, 15, 13, 9, 70,
                                    14, 62, 65, 30, 25, 49, 53, 3, 39,
                                    11, 37, 38, 31, 35, 27, 33, 10};
    return map[key - 'a'];
  }
  if (key >= '0' && key <= '9') {
    static const uint8_t map[10] = {45, 46, 63, 4, 7, 5, 1, 6, 54, 41};
    return map[key - '0'];
  }
  switch (key) {
  case SDLK_SPACE:
    return 17;
  case SDLK_RETURN:
    return 52;
  case SDLK_BACKSPACE:
    return 44;
  case SDLK_SLASH:
    return 61;
  case SDLK_PERIOD:
    return 57;
  case SDLK_MINUS:
    return 47;
  case SDLK_SEMICOLON:
  case SDLK_COLON:
    return 71;
  case SDLK_LEFT:
    return 0;
  case SDLK_UP:
    return 2;
  case SDLK_DOWN:
    return 21;
  case SDLK_RIGHT:
    return 23;
  case SDLK_LSHIFT:
    return 72;
  case SDLK_RSHIFT:
    return 79;
  case SDLK_KP_ENTER:
    return 16;
  case SDLK_KP_0:
    return 19;
  case SDLK_KP_1:
    return 59;
  case SDLK_KP_2:
    return 58;
  case SDLK_KP_3:
    return 56;
  case SDLK_KP_4:
    return 67;
  case SDLK_KP_5:
    return 66;
  case SDLK_KP_6:
    return 64;
  case SDLK_KP_7:
    return 51;
  case SDLK_KP_8:
    return 50;
  case SDLK_KP_9:
    return 48;
  default:
    return -1;
  }
}
void Keyboard(void) {
  if (headless)
    return;
  SDL_Event e;
  while (SDL_PollEvent(&e)) {
    if (e.type == SDL_QUIT)
      running = 0;
    if (e.type == SDL_KEYDOWN && !e.key.repeat &&
        e.key.keysym.sym == SDLK_F11) {
      WarmReset();
      continue;
    }
    if (e.type == SDL_KEYDOWN && !e.key.repeat &&
        e.key.keysym.sym == SDLK_F12) {
      ColdReset();
      continue;
    }
    if (e.type == SDL_KEYDOWN || e.type == SDL_KEYUP) {
      int code = keycode(e.key.keysym.sym);
      if (code >= 0) {
        int row = code / 8, bit = code % 8;
        if (e.type == SDL_KEYDOWN) {
          KeyMap[row] &= (byte) ~(1u << bit);
          if (!e.key.repeat)
            queue_monitor_key(code);
        } else
          KeyMap[row] |= (byte)(1u << bit);
      }
    }
  }
}

static void set_matrix_key(int code, int down) {
  int row = code / 8, bit = code % 8;
  if (down)
    KeyMap[row] &= (byte) ~(1u << bit);
  else
    KeyMap[row] |= (byte)(1u << bit);
}
static int screen_has(const char *text) {
  size_t n = strlen(text);
  for (int row = 0; row < 24; row++)
    for (int col = 0; col + (int)n <= 40; col++)
      if (!memcmp(VRAM + row * 80 + col, text, n))
        return 1;
  return 0;
}
static void inject_key(int code) {
  if (code < 80)
    set_matrix_key(code, 1);
  queue_monitor_key(code);
}
static int ascii_keycode(char value) {
  if (value >= 'A' && value <= 'Z')
    value = (char)(value - 'A' + 'a');
  if (value >= 'a' && value <= 'z') {
    static const uint8_t map[26] = {34, 29, 28, 12, 36, 15, 13, 9, 70,
                                    14, 62, 65, 30, 25, 49, 53, 3, 39,
                                    11, 37, 38, 31, 35, 27, 33, 10};
    return map[value - 'a'];
  }
  if (value >= '0' && value <= '9') {
    static const uint8_t map[10] = {45, 46, 63, 4, 7, 5, 1, 6, 54, 41};
    return map[value - '0'];
  }
  switch (value) {
  case ':':
    return 71;
  case '/':
    return 61;
  case '.':
    return 57;
  case '-':
    return 47;
  case '?':
    return 133;
  case '<':
    return 26;
  case '>':
    return 98;
  default:
    return -1;
  }
}
static int named_keycode(const char *name, size_t length) {
  static const struct {
    const char *name;
    int code;
  } keys[] = {{"START", 128},    {"ENTER", 52},  {"LEFT", 0}, {"RIGHT", 23},
              {"BACKSPACE", 44}, {"STOP", 0x58}, {"KP0", 19}, {"KP1", 59},
              {"KP2", 58},       {"KP3", 56},    {"KP4", 67}, {"KP5", 66},
              {"KP6", 64},       {"KP7", 51},    {"KP8", 50}, {"KP9", 48},
              {"LSHIFT", 72},    {"RSHIFT", 79}};
  for (size_t i = 0; i < sizeof(keys) / sizeof(keys[0]); i++)
    if (strlen(keys[i].name) == length && !memcmp(name, keys[i].name, length))
      return keys[i].code;
  return length == 1 ? ascii_keycode(name[0]) : -1;
}
static int next_action_key(size_t *position) {
  while (auto_action[*position] == ',')
    (*position)++;
  if (!auto_action[*position])
    return -1;
  size_t start = *position;
  while (auto_action[*position] && auto_action[*position] != ',')
    (*position)++;
  return named_keycode(auto_action + start, *position - start);
}
static void automatic_keyboard(int frame) {
  static int stage, pressed = -1, release_frame, next_action_frame,
                    source_cycles_done, source_action_frame = 150,
                    previous_action_code = -1;
  static int wifi_visibility_answered;
  static size_t custom_position, action_position, wifi_password_position;
  static const char wifi_password[] = "password";
  if (pressed >= 0 && frame >= release_frame) {
    set_matrix_key(pressed, 0);
    pressed = -1;
    // Let the monitor scan a release between repeated keys in passwords,
    // URLs (e.g. the slashes in http://) and channel list navigation.
    if ((stage == 2 && wifi_security == 1) || stage == 4)
      return;
  }
  int code = -1;
  if (stage == 0 && auto_wait_opening && screen_has("Emulated WiFi"))
    stage = 1;
  else if (stage == 0 && !auto_wait_opening && frame >= 5) {
    code = 17;
    stage++;
  } else if (stage == 1 && screen_has("Emulated WiFi")) {
    code = 46;
    stage++;
  } else if (stage == 2 && pressed < 0 && !wifi_visibility_answered &&
             screen_has("Sterretjes tonen")) {
    code = wifi_password_visible ? 14 : 25;
    wifi_visibility_answered = 1;
  } else if (stage == 2 && pressed < 0 &&
             (screen_has("Verborgen") || screen_has("Zichtbaar"))) {
    if (wifi_password[wifi_password_position])
      code = ascii_keycode(wifi_password[wifi_password_position++]);
    else
      code = 52;
  } else if (stage == 2 && screen_has("wifi-profiel bewaren?")) {
    code = 25;
    stage++;
  } else if (stage == 3 && !auto_wait_opening && frame >= source_action_frame &&
             screen_has("Kies een bron")) {
    if (source_cycles_done < auto_source_cycles) {
      code = 34;
      source_cycles_done++;
      source_action_frame = frame + 12;
    } else {
      code = ascii_keycode((char)('0' + auto_source));
      stage = (auto_source == 0 || auto_source == 3) ? 4 : 5;
    }
  } else if (stage == 4 && pressed < 0 && auto_source == 3 &&
             screen_has("Kies een zender")) {
    if (auto_channel_page < auto_channel / 9) {
      code = ascii_keycode('n');
      ++auto_channel_page;
    } else {
      code = ascii_keycode('1' + auto_channel % 9);
      stage = 5;
      next_action_frame = frame + 60;
    }
  } else if (stage == 4 && pressed < 0 && auto_source == 0 &&
             screen_has("Basisadres")) {
    if (auto_custom_server && custom_position == 0 && VRAM[8 * 80 + 4] != 0x7f)
      code = 44;
    else if (auto_custom_server && auto_custom_server[custom_position])
      code = ascii_keycode(auto_custom_server[custom_position++]);
    else {
      code = 52;
      stage = 5;
    }
  } else if (stage == 5 && auto_action &&
             (auto_source == 3 || screen_has("NOS Telet") ||
              screen_has("Typ een nieuw") || screen_has("S:") ||
              screen_has("Kies een bron") || screen_has("Kies een zender") ||
              screen_has("HULP 1/2") || screen_has("INFO 2/2") ||
              screen_has("Basisadres") ||
              previous_action_code == ascii_keycode('w')) &&
             frame >= next_action_frame) {
    size_t saved_position = action_position;
    code = next_action_key(&action_position);
    if (code == 0x58 && previous_action_code == ascii_keycode('w') &&
        !screen_has("Kies een netwerk")) {
      action_position = saved_position;
      code = -2;
      next_action_frame = frame + 1;
    } else if (code >= 0) {
      previous_action_code = code;
      next_action_frame = frame + (auto_source == 3 ? 60 : 12);
    } else {
      stage = 6;
    }
  } else if (stage >= 5 &&
             (frame == auto_pause_frame || frame == auto_resume_frame)) {
    code = 34;
  }
  if (code >= 0) {
    fprintf(stderr, "auto: frame %d key %d stage %d\n", frame, code, stage);
    inject_key(code);
    if (code < 80) {
      pressed = code;
      release_frame = frame + 4;
    }
  }
}
static int dump_screen(void) {
  if (!dump_path)
    return 1;
  FILE *f = fopen(dump_path, "wb");
  if (!f)
    return 0;
  for (int row = 0; row < 24; row++) {
    if (fwrite(VRAM + row * 80, 1, 40, f) != 40) {
      fclose(f);
      return 0;
    }
  }
  fclose(f);
  return 1;
}
static int dump_frame(void) {
  if (!dump_frame_path)
    return 1;
  FILE *f = fopen(dump_frame_path, "wb");
  if (!f)
    return 0;
  int ok = fwrite(pixels, 1, sizeof(pixels), f) == sizeof(pixels);
  fclose(f);
  return ok;
}
static int dump_ram(void) {
  if (!dump_ram_path)
    return 1;
  FILE *f = fopen(dump_ram_path, "wb");
  if (!f)
    return 0;
  size_t size = (size_t)RAMSizeKb * 1024;
  int ok = fwrite(RAM, 1, size, f) == size;
  return fclose(f) == 0 && ok;
}
static int dump_fetches(const struct page_backend *backend) {
  if (!dump_fetches_path)
    return 1;
  FILE *f = fopen(dump_fetches_path, "wb");
  if (!f)
    return 0;
  size_t count = backend->request_count < sizeof(backend->requested_subpages)
                     ? backend->request_count
                     : sizeof(backend->requested_subpages);
  int ok = fwrite(backend->requested_subpages, 1, count, f) == count;
  fclose(f);
  return ok;
}
static int dump_pages(const struct page_backend *backend) {
  if (!dump_pages_path)
    return 1;
  FILE *f = fopen(dump_pages_path, "wb");
  if (!f)
    return 0;
  size_t count =
      backend->request_count < sizeof(backend->requested_pages) /
                                   sizeof(backend->requested_pages[0])
          ? backend->request_count
          : sizeof(backend->requested_pages) /
                sizeof(backend->requested_pages[0]);
  for (size_t i = 0; i < count; i++)
    if (fprintf(f, "%u\n", backend->requested_pages[i]) < 0) {
      fclose(f);
      return 0;
    }
  return fclose(f) == 0;
}
static int dump_sources(const struct page_backend *backend) {
  if (!dump_sources_path)
    return 1;
  FILE *f = fopen(dump_sources_path, "wb");
  if (!f)
    return 0;
  size_t count = backend->request_count < sizeof(backend->requested_sources)
                     ? backend->request_count
                     : sizeof(backend->requested_sources);
  int ok = fwrite(backend->requested_sources, 1, count, f) == count;
  return fclose(f) == 0 && ok;
}

static int read_exact(const char *path, uint8_t *dst, size_t size) {
  FILE *f = fopen(path, "rb");
  if (!f) {
    fprintf(stderr, "%s: %s\n", path, strerror(errno));
    return 0;
  }
  int ok = fread(dst, 1, size, f) == size && fgetc(f) == EOF;
  fclose(f);
  return ok;
}
int main(int argc, char **argv) {
  const char *monitor = NULL, *cart = NULL,
             *font = "emulator/assets/Default.fnt", *fixture = NULL;
  int live = 0, frames = 0;
  for (int i = 1; i < argc; i++) {
    if (!strcmp(argv[i], "--monitor") && ++i < argc)
      monitor = argv[i];
    else if (!strcmp(argv[i], "--cartridge") && ++i < argc)
      cart = argv[i];
    else if (!strcmp(argv[i], "--font") && ++i < argc)
      font = argv[i];
    else if (!strcmp(argv[i], "--fixture") && ++i < argc)
      fixture = argv[i];
    else if (!strcmp(argv[i], "--fixture-repeat-subpage"))
      fixture_repeats_next_subpage = 1;
    else if (!strcmp(argv[i], "--stall-fetch"))
      fetch_stall_after = 0;
    else if (!strcmp(argv[i], "--stall-fetch-after") && ++i < argc)
      fetch_stall_after = atoi(argv[i]);
    else if (!strcmp(argv[i], "--no-firmware-fetch-timeout"))
      firmware_fetch_timeout = 0;
    else if (!strcmp(argv[i], "--clock-invalid"))
      clock_valid = 0;
    else if (!strcmp(argv[i], "--live"))
      live = 1;
    else if (!strcmp(argv[i], "--headless"))
      headless = 1;
    else if (!strcmp(argv[i], "--frames") && ++i < argc)
      frames = atoi(argv[i]);
    else if (!strcmp(argv[i], "--auto"))
      auto_keys = 1;
    else if (!strcmp(argv[i], "--auto-source") && ++i < argc)
      auto_source = atoi(argv[i]);
    else if (!strcmp(argv[i], "--auto-channel") && ++i < argc)
      auto_channel = atoi(argv[i]);
    else if (!strcmp(argv[i], "--auto-source-cycles") && ++i < argc)
      auto_source_cycles = atoi(argv[i]);
    else if (!strcmp(argv[i], "--custom-server") && ++i < argc)
      auto_custom_server = argv[i];
    else if (!strcmp(argv[i], "--flash") && ++i < argc)
      flash_path = argv[i];
    else if (!strcmp(argv[i], "--auto-key") && ++i < argc)
      auto_action = argv[i];
    else if (!strcmp(argv[i], "--auto-keys") && ++i < argc)
      auto_action = argv[i];
    else if (!strcmp(argv[i], "--auto-wait-opening"))
      auto_wait_opening = 1;
    else if (!strcmp(argv[i], "--p2wp-version") && ++i < argc)
      protocol_version = atoi(argv[i]);
    else if (!strcmp(argv[i], "--p2wp-status-length") && ++i < argc)
      status_length = atoi(argv[i]);
    else if (!strcmp(argv[i], "--wifi-profile"))
      wifi_profile = 1;
    else if (!strcmp(argv[i], "--wifi-security") && ++i < argc)
      wifi_security = atoi(argv[i]);
    else if (!strcmp(argv[i], "--wifi-connect-frames") && ++i < argc)
      wifi_connect_frames = atoi(argv[i]);
    else if (!strcmp(argv[i], "--wifi-result") && ++i < argc)
      wifi_result = atoi(argv[i]);
    else if (!strcmp(argv[i], "--wifi-password-visible"))
      wifi_password_visible = 1;
    else if (!strcmp(argv[i], "--auto-pause-frame") && ++i < argc)
      auto_pause_frame = atoi(argv[i]);
    else if (!strcmp(argv[i], "--auto-resume-frame") && ++i < argc)
      auto_resume_frame = atoi(argv[i]);
    else if (!strcmp(argv[i], "--dump-screen") && ++i < argc)
      dump_path = argv[i];
    else if (!strcmp(argv[i], "--dump-ram") && ++i < argc)
      dump_ram_path = argv[i];
    else if (!strcmp(argv[i], "--dump-frame") && ++i < argc)
      dump_frame_path = argv[i];
    else if (!strcmp(argv[i], "--dump-fetches") && ++i < argc)
      dump_fetches_path = argv[i];
    else if (!strcmp(argv[i], "--dump-pages") && ++i < argc)
      dump_pages_path = argv[i];
    else if (!strcmp(argv[i], "--dump-sources") && ++i < argc)
      dump_sources_path = argv[i];
    else if (!strcmp(argv[i], "--fail-page") && ++i < argc)
      fail_page = atoi(argv[i]);
    else if (!strcmp(argv[i], "--fail-error") && ++i < argc)
      fail_error = atoi(argv[i]);
    else {
      fprintf(stderr, "bad argument: %s\n", argv[i]);
      return 2;
    }
  }
  if (!monitor || !cart || auto_source < 0 || auto_source > 3 ||
      auto_channel < 0 || auto_channel > 34 ||
      auto_source_cycles < 0 ||
      (auto_source == 0 && auto_keys && !auto_custom_server && !flash_path) ||
      protocol_version < 0 || protocol_version > 255 || wifi_security < 0 ||
      wifi_security > 2 || wifi_connect_frames < 0 || wifi_result < 0 ||
      wifi_result > 5 ||
      (status_length != 0 && status_length != 5 && status_length != 9 &&
       status_length != 13 && status_length != 17 && status_length != 21) ||
      fail_page < 0 || fail_page > 899 || fail_error < 0 || fail_error > 255 ||
      fetch_stall_after < -1 ||
      ((fail_page == 0) != (fail_error == 0))) {
    fprintf(stderr,
            "Usage: p2000t-emulator --monitor ROM --cartridge ROM "
            "[--live|--fixture JSON] [--auto-source 0|1|2|3 --auto-channel 0..34 --custom-server "
            "URL] [--flash FILE] [--p2wp-version N] [--p2wp-status-length "
            "5|9|13|17|21] [--wifi-profile] [--wifi-security 0|1|2] "
            "[--wifi-connect-frames N] [--wifi-result 0..5] "
            "[--wifi-password-visible] [--clock-invalid] "
            "[--stall-fetch|--stall-fetch-after N] "
            "[--no-firmware-fetch-timeout] "
            "[--fail-page PAGE --fail-error CODE]\n");
    return 2;
  }
  uint8_t m[4096], c[16384];
  if (!read_exact(monitor, m, sizeof(m)) || !read_exact(cart, c, sizeof(c)))
    return 1;
  if (SDL_Init(headless ? SDL_INIT_TIMER : SDL_INIT_VIDEO))
    return 1;
  if (!headless) {
    window = SDL_CreateWindow("P2000T Teletekst", SDL_WINDOWPOS_CENTERED,
                              SDL_WINDOWPOS_CENTERED, WIDTH, HEIGHT, 0);
    renderer = SDL_CreateRenderer(window, -1, SDL_RENDERER_ACCELERATED);
    if (!renderer)
      renderer = SDL_CreateRenderer(window, -1, SDL_RENDERER_SOFTWARE);
    texture =
        renderer ? SDL_CreateTexture(renderer, SDL_PIXELFORMAT_ARGB8888,
                                     SDL_TEXTUREACCESS_STREAMING, WIDTH, HEIGHT)
                 : NULL;
    if (!window || !renderer || !texture)
      return 1;
  }
  FontName = font;
  EightyColumnsCard = 0;
  Z80_IPeriod = 2500000 / 50;
  UPeriod = 1;
  // Exercise the smallest supported machine, including monitor workspace.
  RAMSizeKb = 16;
  if (!InitP2000(m, c))
    return 1;
  struct page_backend backend = {.fixture = fixture,
                                 .live = live,
                                 .fixture_repeats_next_subpage =
                                     fixture_repeats_next_subpage,
                                 .fail_page = (uint16_t)fail_page,
                                 .fail_error = (uint8_t)fail_error};
  p2wp_device_init(page_backend_fetch, &backend);
  p2wp_device_set_flash_path(flash_path);
  if (protocol_version)
    p2wp_device_set_protocol_range((uint8_t)protocol_version,
                                   (uint8_t)protocol_version);
  if (status_length)
    p2wp_device_set_status_length((uint8_t)status_length);
  p2wp_device_set_fetch_stall_after(fetch_stall_after);
  p2wp_device_set_fetch_timeout_enabled(firmware_fetch_timeout);
  p2wp_device_set_clock_valid(clock_valid);
  p2wp_device_set_profile_present(wifi_profile);
  p2wp_device_set_wifi_security((uint8_t)wifi_security);
  p2wp_device_set_wifi_connection((unsigned)wifi_connect_frames, (uint8_t)wifi_result);
  // Fast-entry cartridges must boot from reset and enable the clock themselves.
  // Keep the historical direct launch for regular cartridges.
  if (c[0] != 0x58) {
    OutputReg |= 0x40;
    RAM[0x14] = 0x0e;
    RAM[0x15] = 0x50;
    Z80_Regs regs;
    Z80_GetRegs(&regs);
    regs.PC.D = 0x1010;
    Z80_SetRegs(&regs);
  }
  for (int frame = 0; running && (!frames || frame < frames); frame++) {
    if (auto_keys)
      automatic_keyboard(frame);
    Z80_Execute();
    p2wp_device_tick();
    if (!headless)
      SDL_Delay(20);
  }
  RefreshScreen();
  if (auto_keys)
    fprintf(stderr, "auto: final PC=0x%04x queue=%zu\n", Z80_GetPC(),
            queued_tail - queued_head);
  int ok = dump_screen() && dump_frame() && dump_ram() && dump_fetches(&backend) &&
           dump_pages(&backend) && dump_sources(&backend);
  TrashP2000();
  SDL_Quit();
  return ok ? 0 : 1;
}
