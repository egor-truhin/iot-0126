"""
Эмуляция датчика влажности.

Датчик имитирует:
- естественные колебания влажности
- случайную погрешность измерений
- плавное изменение значений

В реальной системе может быть заменен:
- DHT22
- SHT30
- BME280
- другим физическим датчиком влажности.
"""


import random
from app.sensors.base_sensor import BaseSensor, SensorReading


class EmulatedHumiditySensor(BaseSensor):
    """
    Эмуляция датчика влажности.
    """
    def __init__(self, config: dict):
        super().__init__("humidity", config)
        emu = config.get("emulation", {})
        self._base = emu.get("base_value", 50.0)
        self._variance = emu.get("variance", 15.0)
        self._current = self._base
        self._unit = config.get("unit", "percent")

    def read(self) -> SensorReading:
        """
        Генерация текущего значения влажности.
        Returns: SensorReading - показание датчика влажности.
        """
        drift = random.uniform(-0.5, 0.5)
        noise = random.gauss(0, 1.0)
        self._current = self._current + drift + noise
        self._current += (self._base - self._current) * 0.03

        # Ограничение диапазона: 0% - 100%
        self._current = max(0.0, min(100.0, self._current))

        reading = SensorReading(
            sensor_name=self.name,
            value=round(self._current, 2),
            unit=self._unit,
        )
        self._last_reading = reading
        return reading
