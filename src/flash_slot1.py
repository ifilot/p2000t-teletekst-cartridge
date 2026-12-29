#!/usr/bin/env python3
"""@file flash_slot1.py
@brief Check or update bank 01 of a USB-only P2000T MultiROM cartridge.

SPDX-License-Identifier: GPL-3.0-only
"""

import argparse
import binascii
from datetime import datetime
import hashlib
import os
from pathlib import Path
import sys
import time

from sign_cartridge import HEADER_SIZE, ROM_SIZE, verify_bytes

BUILD = Path(__file__).resolve().parents[1] / "build"
BANK = 1
BANKS = 16
BLOCK = 256
USB_ID = (0x03EB, 0x2044)


def crc(data: bytes) -> bytes:
    """@brief Encode the programmer's CRC16-XMODEM.
    @param[in] data Bank or block payload.
    @return Two bytes, high byte first.
    """
    return binascii.crc_hqx(data, 0).to_bytes(2, "big")


def select_port(ports) -> str:
    """@brief Require a single MultiROM USB serial device.
    @param[in] ports Enumerated serial port descriptors.
    @return Device name to open.
    """
    matches = [p.device for p in ports if (p.vid, p.pid) == USB_ID]
    if len(matches) != 1:
        raise ValueError(f"Connect exactly one MultiROM. Found {len(matches)}: {', '.join(matches)}")
    return matches[0]


class MultiROM:
    """One open serial connection from identification through verification."""

    def __init__(self, port):
        """@brief Attach to an open programmer.
        @param[in,out] port Serial transport.
        @return None.
        """
        self.port = port

    def read(self, size: int) -> bytes:
        """@brief Reject truncated replies and timeouts.
        @param[in] size Expected byte count.
        @return Complete response.
        """
        data = self.port.read(size)
        if len(data) != size:
            raise OSError(f"Received {len(data)} of {size} bytes")
        return data

    def send(self, data: bytes):
        """@brief Send an exact binary frame.
        @param[in] data Command or block and CRC.
        @return None.
        """
        if self.port.write(data) != len(data):
            raise OSError("Incomplete serial write")

    def command(self, name: str):
        """@brief Send an eight-byte command and validate its echo.
        @param[in] name ASCII command.
        @return None.
        """
        frame = name.encode("ascii")
        self.send(frame)
        if self.read(8) != frame:
            raise OSError(f"Unexpected echo for {name}")

    def status(self, name: str):
        """@brief Stop at the first device error.
        @param[in] name Active operation.
        @return None.
        """
        code = self.read(1)[0]
        if code:
            raise OSError(f"{name} returned status {code}")

    def identify(self):
        """@brief Check both legacy and current firmware identities and flash ID.
        @return None.
        """
        self.command("READINFO")
        info = self.read(16)
        if info == b"P2000T-FW p01.00":
            self.command("READVERS")
            version = tuple(self.read(3))
        elif info.startswith(b"P2000T-FW v"):
            version = tuple(map(int, info[11:].split(b".")))
        else:
            raise ValueError(f"Unknown programmer {info!r}")
        if not ((0, 1, 0) <= version <= (0, 1, 2) or
                (0, 2, 0) <= version <= (0, 2, 5) or
                version in ((1, 0, 0), (1, 0, 1), (1, 1, 0))):
            raise ValueError(f"Unsupported programmer version {version}")
        self.command("DEVIDSST")
        chip = self.read(2)
        if chip != b"\xbf\xb6":
            raise ValueError(f"Expected SST39SF020 (BF B6), got {chip.hex(' ')}")
        print("MultiROM firmware", ".".join(map(str, version)), "with SST39SF020")

    def read_bank(self, bank: int) -> bytes:
        """@brief Read and CRC-check a bank.
        @param[in] bank Zero-based bank number.
        @return Complete 16 KiB bank.
        """
        name = f"RDBANK{bank:02X}"
        self.command(name)
        self.status(name)
        data = self.read(ROM_SIZE)
        if self.read(2) != crc(data):
            raise OSError(f"CRC mismatch on bank {bank:02}")
        return data

    def program(self, image: bytes):
        """@brief Erase, blank-check and write only the Teletekst bank.
        @param[in] image Validated 16 KiB ROM.
        @return None.
        """
        name = f"ERBANK{BANK:02X}"
        self.command(name)
        self.status(name)
        if self.read_bank(BANK) != b"\xff" * ROM_SIZE:
            raise OSError("Bank 01 failed blank check")
        for offset in range(0, ROM_SIZE, BLOCK):
            data = image[offset:offset + BLOCK]
            if data == b"\xff" * BLOCK:
                continue
            # WRBK uses an absolute block index, unlike the bank commands.
            name = f"WRBK{(BANK * ROM_SIZE + offset) // BLOCK:04X}"
            frame = data + crc(data)
            self.command(name)
            self.status(name)
            self.send(frame)
            self.status(name)


def backup(banks: list[bytes], root: Path):
    """@brief Save and re-read both backups before allowing an erase.
    @param[in] banks CRC-checked original contents.
    @param[in] root Backup parent directory.
    @return None.
    """
    folder = root / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    folder.mkdir(parents=True, exist_ok=False)
    for name, data in [("all-banks.bin", b"".join(banks)), ("bank-01.bin", banks[BANK])]:
        path = folder / name
        with path.open("xb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if path.read_bytes() != data:
            raise OSError(f"Backup verification failed for {path}")
    print(f"Verified backup in {folder}", flush=True)


def update(device: MultiROM, image: bytes, root: Path, write: bool):
    """@brief Check the ROM and cartridge, optionally update and verify all banks.
    @param[in,out] device Connected programmer.
    @param[in] image Local signed ROM.
    @param[in] root Backup parent directory.
    @param[in] write Permit changing bank 01.
    @return None.
    """
    length, checksum = verify_bytes(image)
    if length != ROM_SIZE - HEADER_SIZE or not image[HEADER_SIZE:].startswith(b"P2K-TELETXT"):
        raise ValueError("Expected a fully signed Teletekst ROM")
    print(f"ROM checksum 0x{checksum:04x}, SHA-256 {hashlib.sha256(image).hexdigest()}")
    device.identify()
    banks = [device.read_bank(i) for i in range(BANKS)]
    if banks[BANK] == image:
        print("Bank 01 already matches the ROM. No changes.")
        return
    if not write:
        print("Bank 01 differs from the ROM. Read-only check complete.")
        return
    backup(banks, root)
    print("Programming bank 01. Keep USB connected until verification finishes.", flush=True)
    device.program(image)
    banks[BANK] = image
    for i, expected in enumerate(banks):
        if device.read_bank(i) != expected:
            raise OSError(f"Readback mismatch on bank {i:02}")
    print("Bank 01 matches all 16,384 ROM bytes. All 15 other banks are unchanged.")


def main() -> int:
    """@brief Run the USB check or update.
    @return Zero on success, nonzero on any failure.
    """
    parser = argparse.ArgumentParser(
        allow_abbrev=False,
        description="Check MultiROM bank 01 against build/p2wp-cartridge.bin. "
                    "Remove the cartridge from the powered-off P2000T before connecting USB.",
    )
    parser.add_argument("--write", action="store_true", help="back up and replace bank 01 if different")
    args = parser.parse_args()
    try:
        import serial
        from serial.tools.list_ports import comports
    except ImportError:
        print("Install pyserial with your Python interpreter (-m pip install pyserial).", file=sys.stderr)
        return 1
    try:
        image = (BUILD / "p2wp-cartridge.bin").read_bytes()
        port = select_port(comports())
        print(f"Using {port}. Keep the cartridge outside the P2000T while USB is connected.")
        with serial.Serial(port, 115200, timeout=10, write_timeout=3) as connection:
            connection.dtr = True
            time.sleep(0.25)
            connection.reset_input_buffer()
            update(MultiROM(connection), image, BUILD / "multirom-backups", args.write)
    except (OSError, ValueError) as error:
        print(f"flash_slot1.py: {error}", file=sys.stderr)
        return 1
    print("Disconnect USB before inserting into the powered-off P2000T. DIP 1-4 for bank 01: OFF OFF OFF ON.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
