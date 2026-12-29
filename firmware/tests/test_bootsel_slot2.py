"""Test USB device selection and reset without an attached Pico or pySerial."""

from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import bootsel_slot2 as tool


def port(pid=9, product=tool.PRODUCT):
    return SimpleNamespace(vid=0x2E8A, pid=pid, product=product, device="COM7")


class BootselTests(unittest.TestCase):
    @patch.object(sys, "platform", "linux")
    def test_select_only_one_cartridge(self):
        pico = port()
        others = [port(product="Pico"), port(pid=0x000F)]
        self.assertIs(tool.select_port(others + [pico]), pico)
        for devices in (others, [pico, port(pid=10)]):
            with self.assertRaises(ValueError):
                tool.select_port(devices)

    @patch.object(tool.time, "sleep")
    @patch.object(tool, "bootsel_device")
    def test_wait_for_matching_bootloader(self, detect, sleep):
        for pid, label, boot_pid in [(9, "RP2350", "000f"), (10, "RPI-RP2", "0003")]:
            serial = MagicMock()
            detect.side_effect = [None, None, "drive"]
            tool.reboot(port(pid), serial)
            detect.assert_called_with(label, boot_pid)
            connection = serial.Serial.return_value.__enter__.return_value
            self.assertEqual(connection.baudrate, 1200)
            connection.write.assert_not_called()

    @patch.object(tool.time, "sleep")
    @patch.object(tool, "bootsel_device")
    def test_no_reset_with_existing_drive_and_no_success_on_timeout(self, detect, sleep):
        serial = MagicMock()
        detect.return_value = "drive"
        with self.assertRaises(ValueError):
            tool.reboot(port(), serial)
        serial.Serial.assert_not_called()
        detect.return_value = None
        with self.assertRaises(TimeoutError):
            tool.reboot(port(), serial)
