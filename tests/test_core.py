"""
Тесты для: event bus, events, config loader.
"""

import pytest
import yaml
from datetime import datetime

from app.core.events import Event, Severity, EventType
from app.core.event_bus import EventBus
from app.core.config_loader import load_config, get_sensor_config


class TestEvent:
    def test_event_creation(self):
        event = Event(
            event_type=EventType.SYSTEM,
            severity=Severity.INFO,
            source="test",
            message="hello",
        )
        assert event.source == "test"
        assert event.severity == Severity.INFO

    def test_to_log_string_contains_fields(self):
        event = Event(
            event_type=EventType.THRESHOLD_BREACH,
            severity=Severity.CRITICAL,
            source="temperature_sensor",
            message="Too hot",
        )
        log = event.to_log_string()
        assert "CRITICAL" in log
        assert "temperature_sensor" in log
        assert "Too hot" in log

    def test_to_dict_has_required_keys(self):
        event = Event(
            event_type=EventType.SYSTEM,
            severity=Severity.WARNING,
            source="test",
            message="msg",
        )
        d = event.to_dict()
        assert "timestamp" in d
        assert "severity" in d
        assert "event_type" in d
        assert "message" in d

    def test_timestamp_auto_set(self):
        event = Event(
            event_type=EventType.SYSTEM,
            severity=Severity.INFO,
            source="x",
            message="y",
        )
        assert isinstance(event.timestamp, datetime)

    def test_data_defaults_empty(self):
        event = Event(
            event_type=EventType.SYSTEM,
            severity=Severity.INFO,
            source="x",
            message="y",
        )
        assert event.data == {}


class TestEventBus:
    def test_subscribe_and_receive(self):
        bus = EventBus()
        received = []
        bus.subscribe(received.append)

        event = Event(EventType.SYSTEM, Severity.INFO, "test", "hello")
        bus.publish(event)

        assert len(received) == 1
        assert received[0].message == "hello"

    def test_multiple_subscribers(self):
        bus = EventBus()
        calls_a = []
        calls_b = []
        bus.subscribe(calls_a.append)
        bus.subscribe(calls_b.append)

        bus.publish(Event(EventType.SYSTEM, Severity.INFO, "test", "x"))

        assert len(calls_a) == 1
        assert len(calls_b) == 1

    def test_bad_subscriber_doesnt_break_others(self):
        bus = EventBus()

        def bad_subscriber(event):
            raise RuntimeError("I'm broken")

        received = []
        bus.subscribe(bad_subscriber)
        bus.subscribe(received.append)

        bus.publish(Event(EventType.SYSTEM, Severity.INFO, "test", "x"))
        assert len(received) == 1

    def test_publish_simple(self):
        bus = EventBus()
        received = []
        bus.subscribe(received.append)
        bus.publish_simple("test_src", "simple message", Severity.WARNING)

        assert len(received) == 1
        assert received[0].severity == Severity.WARNING
        assert received[0].source == "test_src"


class TestConfigLoader:
    def test_load_valid_config(self, tmp_path):
        cfg = {
            "system": {"name": "Test", "poll_interval": 5},
            "sensors": {
                "temperature": {
                    "enabled": True,
                    "unit": "celsius",
                    "thresholds": {},
                    "emulation": {"base_value": 22.0},
                }
            },
            "gpio": {"pins": {}, "emulation_path": "/tmp/test_gpio"},
            "logging": {"directory": "logs"},
            "alerts": {},
            "automation": {"rules": []},
        }
        config_file = tmp_path / "config.yaml"
        config_file.write_text(yaml.dump(cfg))
        loaded = load_config(str(config_file))
        assert loaded["system"]["name"] == "Test"

    def test_missing_config_raises(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            load_config(str(tmp_path / "nonexistent.yaml"))

    def test_get_sensor_config(self):
        config = {
            "sensors": {
                "temperature": {"unit": "celsius", "thresholds": {}}
            }
        }
        sensor_cfg = get_sensor_config(config, "temperature")
        assert sensor_cfg["unit"] == "celsius"

    def test_get_sensor_config_missing(self):
        config = {"sensors": {}}
        sensor_cfg = get_sensor_config(config, "nonexistent")
        assert sensor_cfg == {}
