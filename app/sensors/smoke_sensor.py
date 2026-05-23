"""
Эмуляция датчика дыма/газа.

Датчик имитирует:
- нормальный фоновый уровень частиц
- случайные колебания концентрации
- редкие события задымления

В реальной системе может быть заменен:
- MQ-2
- MQ-135
- другими газовыми датчиками.
"""


import random
from app.sensors.base_sensor import BaseSensor, SensorReading


class EmulatedSmokeSensor(BaseSensor):
    """
    Эмуляция датчика дыма
    """

    def __init__(self, config: dict):
        super().__init__("smoke", config)
        emu = config.get("emulation", {})
        self._base = emu.get("base_value", 10.0)
        self._variance = emu.get("variance", 8.0)
        self._current = self._base
        self._unit = config.get("unit", "ppm")

    def read(self) -> SensorReading:
        """
       Генерация текущего уровня задымления
       Returns: SensorReading - показание датчика дыма
       """

        noise = random.gauss(0, 1.0)
        self._current = self._current + noise
        self._current += (self._base - self._current) * 0.1

        # Концентрация дыма не может быть отрицательной
        self._current = max(0.0, self._current)

        # Rare smoke event
        if random.random() < 0.01:
            self._current += random.uniform(50, 200)

        reading = SensorReading(
            sensor_name=self.name,
            value=round(self._current, 2),
            unit=self._unit,
        )
        self._last_reading = reading
        return reading