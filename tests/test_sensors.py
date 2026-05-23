"""
Тесты для датчиков
"""

import pytest
from app.sensors.base_sensor import SensorReading
from app.sensors.temperature_sensor import EmulatedTemperatureSensor
from app.sensors.humidity_sensor import EmulatedHumiditySensor
from app.sensors.smoke_sensor import EmulatedSmokeSensor
from app.sensors.vibration_sensor import EmulatedVibrationSensor
from app.sensors.door_sensor import EmulatedDoorSensor


TEMP_CONFIG = {
    "enabled": True,
    "unit": "celsius",
    "thresholds": {"warning": 28.0, "critical": 35.0, "emergency": 45.0},
    "emulation": {"base_value": 22.0, "variance": 5.0},
}

HUMIDITY_CONFIG = {
    "enabled": True,
    "unit": "percent",
    "thresholds": {"warning_low": 30.0, "warning_high": 70.0, "critical_high": 85.0},
    "emulation": {"base_value": 50.0, "variance": 15.0},
}

SMOKE_CONFIG = {
    "enabled": True,
    "unit": "ppm",
    "thresholds": {"warning": 50.0, "critical": 150.0, "emergency": 300.0},
    "emulation": {"base_value": 10.0, "variance": 8.0},
}

VIBRATION_CONFIG = {
    "enabled": True,
    "unit": "g",
    "thresholds": {"warning": 0.5, "critical": 1.0},
    "emulation": {"base_value": 0.1, "variance": 0.2},
}

DOOR_CONFIG = {
    "enabled": True,
    "emulation": {"open_probability": 0.0},  # always closed for determinism
}


class TestEmulatedTemperatureSensor:
    def setup_method(self):
        self.sensor = EmulatedTemperatureSensor(TEMP_CONFIG)

    def test_read_returns_sensor_reading(self):
        reading = self.sensor.read()
        assert isinstance(reading, SensorReading)

    def test_read_has_correct_sensor_name(self):
        reading = self.sensor.read()
        assert reading.sensor_name == "temperature"

    def test_read_has_correct_unit(self):
        reading = self.sensor.read()
        assert reading.unit == "celsius"

    def test_read_value_is_float(self):
        reading = self.sensor.read()
        assert isinstance(reading.value, float)

    def test_value_in_realistic_range(self):
        for _ in range(20):
            reading = self.sensor.read()
            assert 10.0 <= reading.value <= 70.0, f"Temperature {reading.value} out of range"

    def test_last_reading_updated(self):
        assert self.sensor.get_last_reading() is None
        self.sensor.read()
        assert self.sensor.get_last_reading() is not None

    def test_threshold_normal(self):
        level = self.sensor.check_threshold(22.0)
        assert level is None

    def test_threshold_warning(self):
        level = self.sensor.check_threshold(30.0)
        assert level == "warning"

    def test_threshold_critical(self):
        level = self.sensor.check_threshold(38.0)
        assert level == "critical"

    def test_threshold_emergency(self):
        level = self.sensor.check_threshold(50.0)
        assert level == "emergency"


class TestEmulatedHumiditySensor:
    def setup_method(self):
        self.sensor = EmulatedHumiditySensor(HUMIDITY_CONFIG)

    def test_read_returns_valid_reading(self):
        reading = self.sensor.read()
        assert isinstance(reading, SensorReading)
        assert reading.unit == "percent"

    def test_value_between_0_and_100(self):
        for _ in range(20):
            reading = self.sensor.read()
            assert 0.0 <= reading.value <= 100.0


class TestEmulatedSmokeSensor:
    def setup_method(self):
        self.sensor = EmulatedSmokeSensor(SMOKE_CONFIG)

    def test_read_returns_valid_reading(self):
        reading = self.sensor.read()
        assert isinstance(reading, SensorReading)
        assert reading.unit == "ppm"

    def test_value_non_negative(self):
        for _ in range(20):
            reading = self.sensor.read()
            assert reading.value >= 0.0


class TestEmulatedVibrationSensor:
    def setup_method(self):
        self.sensor = EmulatedVibrationSensor(VIBRATION_CONFIG)

    def test_read_returns_valid_reading(self):
        reading = self.sensor.read()
        assert isinstance(reading, SensorReading)
        assert reading.unit == "g"

    def test_value_non_negative(self):
        for _ in range(20):
            reading = self.sensor.read()
            assert reading.value >= 0.0


class TestEmulatedDoorSensor:
    def setup_method(self):
        self.sensor = EmulatedDoorSensor(DOOR_CONFIG)

    def test_initially_closed(self):
        reading = self.sensor.read()
        assert reading.value == 0.0

    def test_read_returns_binary_value(self):
        for _ in range(10):
            reading = self.sensor.read()
            assert reading.value in (0.0, 1.0)


class TestSensorManager:
    def test_manager_creates_sensors(self):
        from app.sensors.sensor_manager import SensorManager
        config = {
            "temperature": TEMP_CONFIG,
            "smoke": SMOKE_CONFIG,
        }
        manager = SensorManager(config)
        assert "temperature" in manager.list_sensors()
        assert "smoke" in manager.list_sensors()

    def test_manager_read_all(self):
        from app.sensors.sensor_manager import SensorManager
        config = {"temperature": TEMP_CONFIG}
        manager = SensorManager(config)
        readings = manager.read_all()
        assert "temperature" in readings
        assert isinstance(readings["temperature"], SensorReading)

    def test_manager_skips_disabled_sensor(self):
        from app.sensors.sensor_manager import SensorManager
        config = {
            "temperature": {**TEMP_CONFIG, "enabled": False},
            "smoke": SMOKE_CONFIG,
        }
        manager = SensorManager(config)
        assert "temperature" not in manager.list_sensors()
        assert "smoke" in manager.list_sensors()
