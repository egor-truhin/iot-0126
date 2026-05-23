"""
Сервис статистики датчиков.

StatsService отвечает за:
- хранение истории показаний датчиков
- вычисление статистики
- анализ состояния системы

Для каждого датчика сохраняется ограниченная история значений

Используется deque(maxlen=N)
Это позволяет:
- ограничивать использование памяти
- быстро вычислять статистику
- хранить последние значения датчиков

Сервис используется для:
- отображения статистики
- мониторинга
- анализа состояния системы
"""


from collections import deque
from typing import Dict, Optional
from app.sensors.base_sensor import SensorReading


class StatsService:
    """
    Сервис статистики датчиков.

    Хранит последние N значений
    для каждого датчика.
    """

    def __init__(self, history_size: int = 100):
        self._history_size = history_size
        # История показаний датчиков
        # Формат:
        # {
        #     "temperature": deque([...]),
        # }
        self._history: Dict[str, deque] = {}

    def record(self, readings: Dict[str, SensorReading]):
        """
        Сохранение показаний датчиков
        """
        for name, reading in readings.items():
            if name not in self._history:
                self._history[name] = deque(maxlen=self._history_size)
            self._history[name].append(reading.value)

    def get_stats(self, sensor_name: str) -> Optional[dict]:
        """
        Получение статистики датчика
        """
        history = self._history.get(sensor_name)
        if not history:
            return None

        values = list(history)
        return {
            "min": round(min(values), 3),
            "max": round(max(values), 3),
            "avg": round(sum(values) / len(values), 3),
            "last": round(values[-1], 3),
            "samples": len(values),
        }

    def get_all_stats(self) -> Dict[str, dict]:
        """
        Получение статистики всех датчиков
        """
        return {
            name: self.get_stats(name)
            for name in self._history
        }
