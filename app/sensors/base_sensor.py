"""
Данный модуль содержит:
- базовый абстрактный класс BaseSensor;
- структуру SensorReading для хранения показаний датчиков.

Все датчики системы (реальные или эмулируемые) должны наследоваться от BaseSensor.

Это позволяет:
- унифицировать работу с датчиками
- легко заменять эмуляцию реальным оборудованием
- масштабировать систему без изменения основной логики

Пример: EmulatedTemperatureSensor(BaseSensor), RaspberryTemperatureSensor(BaseSensor)
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class SensorReading:
    """
    Структура хранения показаний датчика.
    Используется для передачи данных между компонентами системы.
    Attributes:
    sensor_name - Имя датчика.
    value - Значение датчика.
    unit - Единица измерения.
    timestamp - Время получения значения.
    """
    sensor_name: str
    value: float
    unit: str
    timestamp: datetime = None

    def __post_init__(self):
        """
        Автоматическая установка времени создания показания.
        Если timestamp не передан явно, используется текущее системное время.
        """
        if self.timestamp is None:
            self.timestamp = datetime.now()

    def __str__(self):
        return f"{self.sensor_name}: {self.value:.2f} {self.unit}"


class BaseSensor(ABC):
    def __init__(self, name: str, config: dict):
        """
        Инициализация датчика.
        Args:
        name - Имя датчика.
        config - Конфигурация датчика из config.yaml.
        """
        self.name = name
        self.config = config
        self.enabled = config.get("enabled", True) # Флаг активности датчика
        self._last_reading: Optional[SensorReading] = None

    @abstractmethod
    def read(self) -> SensorReading:
        """
        Чтение текущего значения датчика. Должен быть реализован в каждом дочернем классе.
        Returns: SensorReading - текущее показание датчика.
        """
        pass

    def get_last_reading(self) -> Optional[SensorReading]:
        return self._last_reading

    def get_thresholds(self) -> dict:
        return self.config.get("thresholds", {})

    def check_threshold(self, value: float) -> Optional[str]:
        """
        Проверка превышения пороговых значений.
        Метод анализирует значение датчика и определяет уровень опасности.

        return Уровень тревоги или None.
        """
        thresholds = self.get_thresholds()

        # Order: emergency > critical > warning
        for level in ("emergency", "critical", "warning"):
            if level in thresholds and value >= thresholds[level]:
                return level

        # High/low variants (humidity)
        for level in ("critical_high", "warning_high"):
            if level in thresholds and value >= thresholds[level]:
                return level.replace("_high", "")
        for level in ("warning_low",):
            if level in thresholds and value <= thresholds[level]:
                return "warning"

        return None
