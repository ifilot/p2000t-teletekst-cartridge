# Convenience entry points that build and run the complete project.
#
# The emulator needs CMake, Ninja, SDL2 and libcurl; the cartridge needs
# Docker for the pinned Z88DK toolchain.
# Firmware needs CMake, Ninja, the ARM cross-compiler and PICO_SDK_PATH.

EMULATOR := emulator/build/p2000t-emulator
MONITOR ?= $(if $(P2000_MONITOR_ROM),$(P2000_MONITOR_ROM),emulator/assets/P2000ROM.bin)
FONT := emulator/assets/Default.fnt
CARTRIDGE := build/p2wp-cartridge.bin
# In WSL the USB serial port normally belongs to Windows.
USB_PYTHON ?= $(if $(and $(WSL_INTEROP),$(shell command -v py.exe)),py.exe -3,python3)
SLOT1_PYTHON ?= $(USB_PYTHON)

# Emulator options: EMUFLAGS replaces the network mode, ARGS appends extras
# such as --auto-key or --p2wp-version.
EMUFLAGS ?= --live
ARGS ?=

# $(call run_emulator,<cartridge image>)
run_emulator = $(EMULATOR) --monitor $(MONITOR) --cartridge $(1) --font $(FONT) \
	$(EMUFLAGS) $(ARGS)

.PHONY: all dist run emulator check-emulator-deps rom check-slot1 flash-slot1 bootsel-slot2 firmware test clean

all: emulator rom

# Build the three release artifacts without requiring the emulator.
dist: rom firmware

# Build the emulator and cartridge, then boot the cartridge.
run: emulator rom
	$(call run_emulator,$(CARTRIDGE))

emulator: check-emulator-deps
	$(MAKE) -C emulator

# CMake reports a missing SDL2 or libcurl as a pkg-config failure; name the
# packages instead so a fresh checkout knows what to install.
check-emulator-deps:
	@command -v pkg-config >/dev/null || exit 0; \
	pkg-config --exists sdl2 libcurl || { \
		echo "emulator: SDL2 and libcurl development files are required; install them with:" >&2; \
		echo "  sudo apt install cmake ninja-build libsdl2-dev libcurl4-openssl-dev" >&2; \
		exit 1; }

rom:
	$(MAKE) -C src

check-slot1 flash-slot1: rom
	$(SLOT1_PYTHON) -u src/flash_slot1.py $(if $(filter flash-slot1,$@),--write)

bootsel-slot2:
	$(USB_PYTHON) -u firmware/tools/bootsel_slot2.py

firmware:
	cmake -S firmware -B build/pico_w -G Ninja -DPICO_BOARD=pico_w
	cmake --build build/pico_w
	cp build/pico_w/p2wp-pico.uf2 build/p2wp-pico-w.uf2
	cmake -S firmware -B build/pico2_w -G Ninja -DPICO_BOARD=pico2_w
	cmake --build build/pico2_w
	cp build/pico2_w/p2wp-pico.uf2 build/p2wp-pico-2-w.uf2

test: emulator rom
	$(MAKE) -C emulator test

clean:
	$(MAKE) -C emulator clean
	$(MAKE) -C src clean
	rm -rf build/pico_w build/pico2_w
	rm -f build/p2wp-pico-w.uf2 build/p2wp-pico-2-w.uf2
