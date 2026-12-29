"""Exercise the MultiROM wire protocol without USB or pyserial."""

import binascii
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import flash_slot1 as flash


def frame(data):
    return data + binascii.crc_hqx(data, 0).to_bytes(2, "big")


class Programmer:
    def __init__(self):
        self.banks = [bytes([i]) * 16384 for i in range(16)]
        self.replies = {
            b"READINFO": b"P2000T-FW v0.1.0",
            b"READVERS": bytes([1, 1, 0]),
            b"DEVIDSST": b"\xbf\xb6",
        }
        self.pending = b""
        self.block = None
        self.commands = []

    def read(self, size):
        reply, self.pending = self.pending[:size], self.pending[size:]
        return reply

    def write(self, data):
        assert not self.pending
        if self.block is not None:
            assert len(data) == 258 and frame(data[:-2]) == data
            start = (self.block - 64) * 256
            self.banks[1] = self.banks[1][:start] + data[:-2] + self.banks[1][start + 256:]
            self.block = None
            self.pending = b"\0"
            return len(data)

        assert len(data) == 8
        self.commands.append(data)
        self.pending = data
        if data in self.replies:
            self.pending += self.replies[data]
        elif data.startswith(b"RDBANK"):
            self.pending += b"\0" + frame(self.banks[int(data[6:], 16)])
        elif data == b"ERBANK01":
            self.banks[1] = b"\xff" * 16384
            self.pending += b"\0"
        else:
            assert data.startswith(b"WRBK")
            self.block = int(data[4:], 16)
            assert 64 <= self.block <= 127
            self.pending += b"\0"
        return len(data)


@pytest.fixture
def rom():
    payload = b"P2K-TELETXT".ljust(16378, b"\xff") + b"!"
    return b"\x5e\xfb\x3f" + (-sum(payload) & 65535).to_bytes(2, "little") + payload


def test_select_exactly_one():
    device = SimpleNamespace(vid=0x03EB, pid=0x2044, device="COM7")
    bootloader = SimpleNamespace(vid=0x03EB, pid=0x204A, device="COM8")
    assert flash.select_port([device, bootloader]) == "COM7"
    for devices in ([bootloader], [device, device]):
        with pytest.raises(ValueError):
            flash.select_port(devices)


@pytest.mark.parametrize("marker", [0x58, 0x5E])
def test_update_and_repeat(tmp_path, rom, marker):
    rom = bytes([marker]) + rom[1:]
    port = Programmer()
    before = port.banks.copy()
    device = flash.MultiROM(port)
    flash.update(device, rom, tmp_path, False)
    assert port.banks == before and not list(tmp_path.iterdir())
    flash.update(device, rom, tmp_path, True)
    folder, = tmp_path.iterdir()
    assert (folder / "all-banks.bin").read_bytes() == b"".join(before)
    assert (folder / "bank-01.bin").read_bytes() == before[1]
    assert port.banks == before[:1] + [rom] + before[2:]
    assert port.commands[-16:] == [f"RDBANK{i:02X}".encode() for i in range(16)]
    flash.update(device, rom, tmp_path, True)
    assert port.commands.count(b"ERBANK01") == 1
    assert [c for c in port.commands if c.startswith(b"WRBK")] == [b"WRBK0040", b"WRBK007F"]


@pytest.mark.parametrize("failure", ["rom", "identity", "version", "chip", "status", "crc", "backup"])
def test_abort_before_erase(tmp_path, rom, failure):
    port = Programmer()
    port.replies[b"READINFO"] = b"P2000T-FW p01.00"
    if failure == "rom":
        rom = rom[:-1] + b"?"
    elif failure == "identity":
        port.replies[b"READINFO"] = bytes(16)
    elif failure == "version":
        port.replies[b"READVERS"] = bytes([9, 0, 0])
    elif failure == "chip":
        port.replies[b"DEVIDSST"] = bytes(2)
    elif failure == "status":
        port.replies[b"RDBANK01"] = b"\x04"
    elif failure == "crc":
        port.replies[b"RDBANK0F"] = b"\0" + port.banks[15] + bytes(2)
    else:
        tmp_path = tmp_path / "file"
        tmp_path.touch()
    with pytest.raises((OSError, ValueError)):
        flash.update(flash.MultiROM(port), rom, tmp_path, True)
    assert b"ERBANK01" not in port.commands


@pytest.mark.parametrize("bank", [1, 15])
def test_readback_mismatch(tmp_path, rom, bank):
    class FaultyDevice(flash.MultiROM):
        def program(self, image):
            super().program(image)
            self.port.banks[bank] = bytes(16384)

    with pytest.raises(OSError, match=f"Readback mismatch on bank {bank:02}"):
        flash.update(FaultyDevice(Programmer()), rom, tmp_path, True)


@pytest.mark.parametrize("command", [b"ERBANK01", b"WRBK0040"])
def test_stop_on_programmer_failure(tmp_path, rom, command):
    port = Programmer()
    port.replies[command] = b"\x05"
    with pytest.raises(OSError, match="status 5"):
        flash.update(flash.MultiROM(port), rom, tmp_path, True)
    assert port.commands[-1] == command
    folder, = tmp_path.iterdir()
    assert (folder / "bank-01.bin").read_bytes() == b"\x01" * 16384
