"""
Система уведомлений и тревог.

AlertManager отвечает за:
- генерацию warning событий
- контроль cooldown периода
- предотвращение spam-уведомлений
- вывод предупреждений в консоль

Cooldown используется для защиты от постоянной генерации одинаковых alert-событий.
"""

import time
from typing import Dict
from app.core.events import Event, Severity, EventType
from app.core.event_bus import EventBus

# Соответствие уровней тревоги и severity событий
SEVERITY_MAP = {
    "warning": Severity.WARNING,
    "critical": Severity.CRITICAL,
    "emergency": Severity.EMERGENCY,
}

# ANSI-цвета терминала
COLORS = {
    Severity.INFO: "\033[37m", # white
    Severity.WARNING: "\033[33m", # yellow
    Severity.CRITICAL: "\033[31m", # red
    Severity.EMERGENCY: "\033[1;31m", # bold red
}
RESET = "\033[0m"


class AlertManager:
    """
    Менеджер уведомлений системы.
    """

    def __init__(self, event_bus: EventBus, alerts_config: dict):
        self._bus = event_bus
        self._cooldown = alerts_config.get("cooldown", 60)
        self._channels = alerts_config.get("channels", {})
        # Последние alert-события
        self._last_alert: Dict[tuple, float] = {}

    def check_and_alert(self, sensor_name: str, value: float, unit: str, threshold_level: str):
        """
        Проверка и генерация alert-события.
        Args:
            sensor_name - Имя датчика
            value - Значение датчика
            unit - Единица измерения
            threshold_level - Уровень тревоги
        """
        key = (sensor_name, threshold_level)
        now = time.time()

        # Проверка cooldown
        if now - self._last_alert.get(key, 0) < self._cooldown:
            return

        self._last_alert[key] = now
        severity = SEVERITY_MAP.get(threshold_level, Severity.WARNING)

        message = (
            f"Превышение порога датчика {sensor_name.upper()}: "
            f"{value:.2f} {unit} [{threshold_level.upper()}]"
        )

        event = Event(
            event_type=EventType.THRESHOLD_BREACH,
            severity=severity,
            source=f"{sensor_name}_sensor",
            message=message,
            data={"value": value, "unit": unit, "level": threshold_level},
        )

        self._bus.publish(event)

        if self._channels.get("console", True):
            color = COLORS.get(severity, "")
            print(f"{color}⚠ ТРЕВОГА: {message}{RESET}")

    def clear_alert(self, sensor_name: str, threshold_level: str):
        """
        Сброс cooldown alert-события.
        """
        self._last_alert.pop((sensor_name, threshold_level), None)
