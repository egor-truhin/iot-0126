"""
Тесты для GPIO эмуляции and device controller.
"""

import pytest

from app.gpio.gpio_interface import BaseGPIO, FilesystemGPIO
from app.gpio.device_controller import DeviceController


@pytest.fixture
def tmp_gpio(tmp_path):
    return FilesystemGPIO(str(tmp_path / "gpio"))


class TestFilesystemGPIO:
    def test_setup_creates_pin_file(self, tmp_gpio, tmp_path):
        tmp_gpio.setup(17, BaseGPIO.OUTPUT)
        pin_file = tmp_path / "gpio" / "pin_17"
        assert pin_file.exists()

    def test_write_high(self, tmp_gpio, tmp_path):
        tmp_gpio.setup(17, BaseGPIO.OUTPUT)
        tmp_gpio.write(17, BaseGPIO.HIGH)
        content = (tmp_path / "gpio" / "pin_17").read_text()
        assert content == "1"

    def test_write_low(self, tmp_gpio, tmp_path):
        tmp_gpio.setup(17, BaseGPIO.OUTPUT)
        tmp_gpio.write(17, BaseGPIO.HIGH)
        tmp_gpio.write(17, BaseGPIO.LOW)
        content = (tmp_path / "gpio" / "pin_17").read_text()
        assert content == "0"

    def test_read_after_write(self, tmp_gpio):
        tmp_gpio.setup(17, BaseGPIO.OUTPUT)
        tmp_gpio.write(17, 1)
        assert tmp_gpio.read(17) == 1

    def test_read_default_is_low(self, tmp_gpio):
        tmp_gpio.setup(17, BaseGPIO.OUTPUT)
        assert tmp_gpio.read(17) == 0

    def test_write_to_input_raises(self, tmp_gpio):
        tmp_gpio.setup(17, BaseGPIO.INPUT)
        with pytest.raises(ValueError):
            tmp_gpio.write(17, 1)

    def test_cleanup_resets_pins(self, tmp_gpio, tmp_path):
        tmp_gpio.setup(17, BaseGPIO.OUTPUT)
        tmp_gpio.write(17, 1)
        tmp_gpio.cleanup()
        content = (tmp_path / "gpio" / "pin_17").read_text()
        assert content == "0"

    def test_dump_state(self, tmp_gpio):
        tmp_gpio.setup(17, BaseGPIO.OUTPUT)
        tmp_gpio.setup(27, BaseGPIO.OUTPUT)
        tmp_gpio.write(17, 1)
        states = tmp_gpio.dump_state()
        assert states[17] == 1
        assert states[27] == 0


PINS = {
    "fan_cooling": 17,
    "fan_ventilation": 27,
    "alarm_buzzer": 22,
    "alarm_led_red": 23,
    "alarm_led_yellow": 24,
    "backup_power": 25,
    "lights": 12,
}


class TestDeviceController:
    @pytest.fixture
    def controller(self, tmp_gpio):
        return DeviceController(tmp_gpio, PINS)

    def test_initial_all_off(self, controller):
        states = controller.get_all_states()
        assert all(not v for v in states.values())

    def test_enable_cooling(self, controller):
        controller.enable_cooling()
        assert controller.get_state("fan_cooling") is True

    def test_disable_cooling(self, controller):
        controller.enable_cooling()
        controller.disable_cooling()
        assert controller.get_state("fan_cooling") is False

    def test_enable_alarm_sets_multiple_devices(self, controller):
        controller.enable_alarm()
        assert controller.get_state("alarm_buzzer") is True
        assert controller.get_state("alarm_led_red") is True

    def test_disable_alarm(self, controller):
        controller.enable_alarm()
        controller.disable_alarm()
        assert controller.get_state("alarm_buzzer") is False
        assert controller.get_state("alarm_led_red") is False

    def test_shutdown_all_turns_everything_off(self, controller):
        controller.enable_cooling()
        controller.enable_alarm()
        controller.enable_ventilation()

        controller.shutdown_all()

        states = controller.get_all_states()

        # Обычные устройства выключены
        assert states["fan_cooling"] is False
        assert states["fan_ventilation"] is False

        # Аварийная сигнализация остается активной
        assert states["alarm_buzzer"] is True
        assert states["alarm_led_red"] is True

    def test_unknown_device_raises(self, tmp_gpio):
        ctrl = DeviceController(tmp_gpio, PINS)
        with pytest.raises(ValueError):
            ctrl._set_device("nonexistent_device", True)
