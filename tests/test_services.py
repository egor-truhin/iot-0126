"""
Тесты для alert manager and stats service.
"""


import pytest
from app.core.events import Severity, EventType
from app.core.event_bus import EventBus
from app.alerts.alert_manager import AlertManager
from app.services.stats_service import StatsService
from app.sensors.base_sensor import SensorReading
from datetime import datetime


def make_reading(name, value, unit="celsius"):
    return SensorReading(sensor_name=name, value=value, unit=unit, timestamp=datetime.now())


class TestAlertManager:
    @pytest.fixture
    def setup(self):
        bus = EventBus()
        alerts_cfg = {"cooldown": 0, "channels": {"console": False, "file": False}}
        manager = AlertManager(bus, alerts_cfg)
        received = []
        bus.subscribe(received.append)
        return manager, received

    def test_alert_fires_event(self, setup):
        manager, received = setup
        manager.check_and_alert("temperature", 36.0, "celsius", "critical")
        assert len(received) == 1
        assert received[0].severity == Severity.CRITICAL

    def test_alert_respects_cooldown(self):
        bus = EventBus()
        cfg = {"cooldown": 60, "channels": {"console": False}}
        manager = AlertManager(bus, cfg)
        received = []
        bus.subscribe(received.append)

        manager.check_and_alert("temperature", 36.0, "celsius", "critical")
        manager.check_and_alert("temperature", 37.0, "celsius", "critical")

        assert len(received) == 1  # second call blocked by cooldown

    def test_warning_severity_mapping(self, setup):
        manager, received = setup
        manager.check_and_alert("humidity", 75.0, "percent", "warning")
        assert received[0].severity == Severity.WARNING

    def test_emergency_severity_mapping(self, setup):
        manager, received = setup
        manager.check_and_alert("smoke", 350.0, "ppm", "emergency")
        assert received[0].severity == Severity.EMERGENCY

    def test_clear_alert_removes_cooldown(self):
        bus = EventBus()
        cfg = {"cooldown": 9999, "channels": {"console": False}}
        manager = AlertManager(bus, cfg)
        received = []
        bus.subscribe(received.append)

        manager.check_and_alert("temperature", 36.0, "celsius", "critical")
        manager.clear_alert("temperature", "critical")
        manager.check_and_alert("temperature", 36.0, "celsius", "critical")

        assert len(received) == 2


class TestStatsService:
    def test_empty_stats_returns_none(self):
        stats = StatsService()
        assert stats.get_stats("temperature") is None

    def test_stats_after_recording(self):
        stats = StatsService()
        readings = {"temperature": make_reading("temperature", 25.0)}
        stats.record(readings)
        result = stats.get_stats("temperature")
        assert result is not None
        assert result["last"] == 25.0
        assert result["min"] == 25.0
        assert result["max"] == 25.0
        assert result["samples"] == 1

    def test_stats_average(self):
        stats = StatsService()
        for v in [20.0, 30.0]:
            stats.record({"temperature": make_reading("temperature", v)})
        result = stats.get_stats("temperature")
        assert result["avg"] == 25.0
        assert result["min"] == 20.0
        assert result["max"] == 30.0

    def test_history_size_limit(self):
        stats = StatsService(history_size=5)
        for i in range(10):
            stats.record({"temperature": make_reading("temperature", float(i))})
        result = stats.get_stats("temperature")
        assert result["samples"] == 5

    def test_get_all_stats(self):
        stats = StatsService()
        stats.record({
            "temperature": make_reading("temperature", 25.0),
            "humidity": make_reading("humidity", 55.0, "percent"),
        })
        all_stats = stats.get_all_stats()
        assert "temperature" in all_stats
        assert "humidity" in all_stats
