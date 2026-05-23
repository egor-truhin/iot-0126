"""
Эмуляция датчика температуры.

Датчик имитирует:
- плавное изменение температуры
- случайную погрешность измерений
- редкие температурные скачки

В реальной системе может быть заменен:
- DHT22
- SHT30
- DS18B20
- другим физическим датчиком температуры.
"""


import random
from app.sensors.base_sensor import BaseSensor, SensorReading


class EmulatedTemperatureSensor(BaseSensor):
    """
    Эмуляция датчика температуры.
    """

    def __init__(self, config: dict):
        super().__init__("temperature", config)
        emu = config.get("emulation", {})
        self._base = emu.get("base_value", 22.0)
        self._variance = emu.get("variance", 5.0)
        self._current = self._base
        self._unit = config.get("unit", "celsius")

    def read(self) -> SensorReading:
        """
        Генерация текущего значения температуры.
        returns: SensorReading - текущее показание температуры.
        """

        # Плавное изменение температуры
        drift = random.uniform(-0.3, 0.3)

        # Небольшая случайная погрешность датчика
        noise = random.gauss(0, 0.5)

        # Обновление текущего значения
        self._current = self._current + drift + noise

        # Постепенное возвращение к базовой температуре помещения
        self._current += (self._base - self._current) * 0.05

        # Ограничение допустимого диапазона
        self._current = max(15.0, min(60.0, self._current))

        # Редкий резкий скачок температуры для тестирования тревог
        if random.random() < 0.03:
            spike = random.uniform(5, 15)
            self._current += spike

        # Формирование объекта показания
        reading = SensorReading(
            sensor_name=self.name,
            value=round(self._current, 2),
            unit=self._unit,
        )
        self._last_reading = reading
        return reading