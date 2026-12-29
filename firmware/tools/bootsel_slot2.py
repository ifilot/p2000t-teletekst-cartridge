#!/usr/bin/env python3
"""Reboot one Teletekst Pico into BOOTSEL over USB, without writing flash.

SPDX-License-Identifier: GPL-3.0-only
"""

import argparse
from pathlib import Path
import re
import subprocess
import sys
import time

# SDK CDC product ID -> (BOOTSEL volume name, ROM USB product ID)
BOARDS = {0x000A: ("RPI-RP2", "0003"), 0x0009: ("RP2350", "000f")}
PRODUCT = "P2000T Teletekst"


def product_name(port):
    """Windows exposes the USB product string on the composite parent."""
    if sys.platform != "win32":
        return port.product
    if not re.fullmatch(r"[0-9a-fA-F]{16}", port.serial_number or ""):
        return None
    parent = rf"USB\VID_2E8A&PID_{port.pid:04X}\{port.serial_number}"
    return subprocess.check_output([
        "powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
        f"(Get-PnpDeviceProperty -InstanceId '{parent}' "
        "-KeyName DEVPKEY_Device_BusReportedDeviceDesc -ErrorAction Stop).Data",
    ], text=True, timeout=10).strip()


def select_port(ports):
    matches = [p for p in ports if p.vid == 0x2E8A and p.pid in BOARDS
               and product_name(p) == PRODUCT]
    if not matches:
        raise ValueError("No running Teletekst Pico found. For older firmware, connect while holding BOOTSEL.")
    if len(matches) > 1:
        raise ValueError("Multiple Teletekst cartridges found. Connect only one.")
    return matches[0]


def bootsel_device(label, usb_pid):
    """Look for the ROM drive on Windows or the USB boot device on Linux."""
    if sys.platform == "win32":
        import ctypes
        for letter in "DEFGHIJKLMNOPQRSTUVWXYZ":
            root = letter + ":\\"
            if ctypes.windll.kernel32.GetDriveTypeW(root) != 2:  # DRIVE_REMOVABLE
                continue
            try:
                info = (Path(root) / "INFO_UF2.TXT").read_text(encoding="ascii")
            except (OSError, UnicodeError):
                continue
            if f"Board-ID: {label}" in info.splitlines():
                return root
    elif sys.platform == "darwin":
        drive = Path("/Volumes") / label
        if (drive / "INFO_UF2.TXT").exists():
            return str(drive)
    else:
        for path in Path("/sys/bus/usb/devices").glob("*/idVendor"):
            try:
                if (path.read_text().strip() == "2e8a" and
                        path.with_name("idProduct").read_text().strip() == usb_pid):
                    return str(path.parent)
            except OSError:
                continue
    return None


def reboot(port, serial):
    label, usb_pid = BOARDS[port.pid]
    if bootsel_device(label, usb_pid):
        raise ValueError(f"A {label} boot device is already attached. Check the drive first.")
    print(f"Requesting BOOTSEL on {port.device} ({label})...")
    with serial.Serial(port.device, 115200, timeout=1) as connection:
        # The SDK resets inside SET_LINE_CODING. The port can vanish before
        # the host driver finishes acknowledging the new settings.
        try:
            connection.baudrate = 1200
        except OSError:
            pass
    for _ in range(60):
        time.sleep(0.25)
        device = bootsel_device(label, usb_pid)
        if device:
            print(f"BOOTSEL ready: {label} ({device}). No firmware written.")
            return
    raise TimeoutError(f"Could not confirm {label} within 15 seconds. Check the USB drive.")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="identify the running cartridge without resetting it")
    args = parser.parse_args()
    try:
        import serial
        from serial.tools.list_ports import comports
    except ImportError:
        sys.exit("Install pySerial with your Python interpreter (-m pip install pyserial).")
    try:
        port = select_port(comports())
        if args.check:
            print(f"{PRODUCT} on {port.device}, expected BOOTSEL drive {BOARDS[port.pid][0]}")
        else:
            reboot(port, serial)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(f"bootsel_slot2.py: {error}")


if __name__ == "__main__":
    main()
