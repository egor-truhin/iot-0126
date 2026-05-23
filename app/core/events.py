"""
Модели событий системы.

Модуль содержит:
- уровни важности событий
- типы событий
- структуру Event

События используются для:
- логирования
- мониторинга
- уведомлений
- взаимодействия между компонентами системы

Пример события: Температура превышена - Создание Event - Публикация через EventBus - Обработка подписчиками
"""


from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class Severity(str, Enum):
    """
    Уровень важности события.
    """
    INFO = "INFO" # Информационное сообщение
    WARNING = "WARNING" # Предупреждение
    CRITICAL = "CRITICAL" # Критическая ситуация
    EMERGENCY = "EMERGENCY" # Аварийная ситуация


class EventType(str, Enum):
    """
    Тип события системы.
    """
    SENSOR_READ = "SENSOR_READ" # Чтение датчика
    THRESHOLD_BREACH = "THRESHOLD_BREACH" # Превышение порога
    DEVICE_STATE_CHANGE = "DEVICE_STATE_CHANGE" # Изменение состояния устройства
    ALERT_SENT = "ALERT_SENT" # Отправка уведомления
    SYSTEM = "SYSTEM" # Системное событие
    ERROR = "ERROR" # Ошибка системы


@dataclass
class Event:
    """
    Событие системы
    Attributes:
        event_type - Тип события.
        severity - Уровень важности.
        source - Источник события.
        message - Текст события.
        timestamp - Время создания события.
        data - Дополнительные данные.
    """

    event_type: EventType
    severity: Severity
    source: str # Источник события - temperature_sensor, automation, gpio ...
    message: str
    timestamp: datetime = field(default_factory=datetime.now)
    data: dict = field(default_factory=dict)

    def to_log_string(self) -> str:
        """
        Преобразование события в строку для логирования
        """
        ts = self.timestamp.strftime("%Y-%m-%d %H:%M:%S")
        data_str = f" | data={self.data}" if self.data else ""
        return f"[{ts}] [{self.severity.value}] [{self.event_type.value}] {self.source}: {self.message}{data_str}"

    def to_dict(self) -> dict:
        """
        (на будущее)
        Преобразование события в словарь.
        Используется:
        - для API;
        - JSON-сериализации
        - передачи по сети
        - сохранения в БД
        """
        return {
            "timestamp": self.timestamp.isoformat(),
            "severity": self.severity.value,
            "event_type": self.event_type.value,
            "source": self.source,
            "message": self.message,
            "data": self.data,
        }
