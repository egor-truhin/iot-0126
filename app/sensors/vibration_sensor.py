"""
Эмуляция датчика вибрации.

Датчик имитирует:
- небольшие фоновые вибрации оборудования
- редкие всплески вибрации
- нестабильность работы серверной инфраструктуры

В реальной системе может быть заменен:
- MPU-6050
- ADXL345
- другими акселерометрами/вибродатчиками
"""


import random
from app.sensors.base_sensor import BaseSensor, SensorReading


class EmulatedVibrationSensor(BaseSensor):
    """
    Эмуляция датчика вибрации
    """

    def __init__(self, config: dict):
        super().__init__("vibration", config)
        emu = config.get("emulation", {})
        self._base = emu.get("base_value", 0.1)
        self._unit = "g"

    def read(self) -> SensorReading:
        """
        Генерация текущего значения вибрации.
        returns: SensorReading - показание датчика вибрации.
        """
        # Генерация фоновой вибрации
        # abs() используется для исключения отрицательных значений
        value = abs(random.gauss(self._base, 0.05))

        # Редкий всплеск вибрации - Используется для тестирования аварийных сценариев
        if random.random() < 0.02:
            value += random.uniform(0.3, 1.2)

        reading = SensorReading(
            sensor_name=self.name,
            value=round(value, 3),
            unit=self._unit,
        )
        self._last_reading = reading
        return reading