"""
Эмуляция датчика состояния двери.

Датчик имитирует:
- открытие двери серверного помещения
- закрытие двери
- случайные события доступа

В реальной системе может быть заменен:
- герконовым датчиком
- магнитным контактом
- цифровым GPIO-датчиком
"""


import random
from app.sensors.base_sensor import BaseSensor, SensorReading


class EmulatedDoorSensor(BaseSensor):
    """
    Эмуляция датчика двери.
    Значения: 1.0 — дверь открыта, 0.0 — дверь закрыта
    """

    def __init__(self, config: dict):
        super().__init__("door", config)
        emu = config.get("emulation", {})

        # Вероятность открытия двери, используется для моделирования случайного доступа в помещение
        self._open_probability = emu.get("open_probability", 0.05)
        self._is_open = False

    def read(self) -> SensorReading:
        """
        Генерация текущего состояния двери
        Returns: SensorReading - текущее состояние двери.
        """
        # Если дверь открыта — существует вероятность закрытия
        if self._is_open:
            # Дверь постепенно стремится закрыться
            if random.random() < 0.4:
                self._is_open = False
        # Если дверь закрыта — существует вероятность открытия
        else:
            if random.random() < self._open_probability:
                self._is_open = True

        reading = SensorReading(
            sensor_name=self.name,
            value=1.0 if self._is_open else 0.0,
            unit="open",
        )
        self._last_reading = reading
        return reading

    def is_open(self) -> bool:
        """
        Проверка состояния двери.
        Returns: True — дверь открыта, False — дверь закрыта
        """
        return self._is_open