# Build, document, sign, and smoke-test the sole C-based P2000T cartridge ROM.
# SPDX-License-Identifier: GPL-3.0-only

ROM := ../build/p2wp-cartridge.bin
PYTHON ?= python3
SIGNER := sign_cartridge.py
Z88DK_IMAGE := z88dk/z88dk:2.4@sha256:7da21d721a76bf25db518f2415b859b2dfe215ccd059f117cb6ec052251ac2ae
Z88DK_DOCKER := docker run --rm \
	--user $(shell id -u):$(shell id -g) \
	-v $(abspath ..):/src -w /src/src $(Z88DK_IMAGE)
BUILD := ../build/cartridge
ZCC ?= $(Z88DK_DOCKER) /opt/z88dk/bin/zcc
ZCC_FLAGS := -compiler=sdcc -clib=default --opt-code-size \
	-I$(BUILD) --max-allocs-per-node10000 -SO3
PACK_ARGS := --data $(BUILD)/p2wp-cartridge_DATA.bin \
	--map $(BUILD)/p2wp-cartridge.map --report $(BUILD)/measurements.json
MODULES := main p2wp wifi ui menu teletekst platform
ASSEMBLY := $(addprefix $(BUILD)/,$(addsuffix -c.asm,$(MODULES)))
HEADERS := app.h ui.h p2wp.h platform.h
.PHONY: all lint smoke sign verify check-version clean

all: $(ROM)

.DELETE_ON_ERROR:

lint:
	clang-format --dry-run --Werror *.c *.h
	$(PYTHON) check_doxygen_style.py *.c *.h \
		crt0.asm platform.asm build_info.py check_doxygen_style.py \
		make_cartridge_rom.py sign_cartridge.py screens.py
	cd .. && doxygen docs/Doxyfile.cartridge

$(BUILD):
	mkdir -p $@

$(BUILD)/layouts.h: screens.py version.h | $(BUILD)
	$(PYTHON) screens.py > $@

$(BUILD)/ui-c.asm: $(BUILD)/build_info.h
$(BUILD)/build_info.h: build_info.py $(addsuffix .c,$(MODULES)) $(HEADERS) $(BUILD)/layouts.h platform.asm crt0.asm Makefile | $(BUILD)
	$(PYTHON) build_info.py > $@

$(BUILD)/%-c.asm: %.c $(HEADERS) $(BUILD)/layouts.h Makefile | $(BUILD)
	$(ZCC) +embedded $(ZCC_FLAGS) -a -o $@ $<

$(ROM): $(ASSEMBLY) platform.asm crt0.asm make_cartridge_rom.py $(SIGNER)
	$(ZCC) +embedded $(ZCC_FLAGS) -crt0=crt0.asm -m \
		-o $(BUILD)/p2wp-cartridge $(ASSEMBLY) platform.asm
	$(PYTHON) make_cartridge_rom.py $(PACK_ARGS) \
		$(BUILD)/p2wp-cartridge $(ROM)
	$(PYTHON) $(SIGNER) $(ROM)
	$(PYTHON) $(SIGNER) --verify $(ROM)

smoke: $(ROM)
	$(PYTHON) -m pytest -q tests ../emulator/tests/test_cartridge.py

sign: $(ROM)
	$(PYTHON) $(SIGNER) $(ROM)

check-version:
	$(PYTHON) ../firmware/tests/check_release_version.py

verify: check-version $(ROM)
	$(PYTHON) make_cartridge_rom.py $(PACK_ARGS) --verify \
		$(BUILD)/p2wp-cartridge $(ROM)
	$(PYTHON) $(SIGNER) --verify $(ROM)

clean:
	rm -f $(ROM)
	rm -rf $(BUILD)
