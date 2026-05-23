"""
Менеджер датчиков

Отвечает за:
- создание датчиков на основе конфигурации
- хранение экземпляров датчиков
- единый интерфейс чтения данных со всех датчиков
"""

from typing import Dict, List
from app.sensors.base_sensor import BaseSensor, SensorReading
from app.sensors.temperature_sensor import EmulatedTemperatureSensor
from app.sensors.humidity_sensor import EmulatedHumiditySensor
from app.sensors.smoke_sensor import EmulatedSmokeSensor
from app.sensors.vibration_sensor import EmulatedVibrationSensor
from app.sensors.door_sensor import EmulatedDoorSensor

# Реестр датчиков - связывает имя датчика из конфигурации с классом, который нужно создать.

# Пример: "temperature" -> EmulatedTemperatureSensor

# Для подключения реального датчика достаточно:
# - создать новый класс датчика
# - зарегистрировать его здесь
# - актуализировать конфиг

SENSOR_REGISTRY = {
    "temperature": EmulatedTemperatureSensor,
    "humidity": EmulatedHumiditySensor,
    "smoke": EmulatedSmokeSensor,
    "vibration": EmulatedVibrationSensor,
    "door": EmulatedDoorSensor,
}


class SensorManager:
    def __init__(self, sensors_config: dict):
        # Мапа активных датчиков
        self._sensors: Dict[str, BaseSensor] = {}
        # Инициализация датчиков
        self._init_sensors(sensors_config)

    def _init_sensors(self, sensors_config: dict):
        for sensor_name, sensor_config in sensors_config.items():
            # Пропуск отключенных датчиков
            if not sensor_config.get("enabled", True):
                continue

            cls = SENSOR_REGISTRY.get(sensor_name)

            # Если датчик неизвестен — пропускаем
            if cls is None:
                print(f"[SensorManager] Неизвестный датчик '{sensor_name}', пропуск.")
                continue

            # Создание экземпляра датчика
            self._sensors[sensor_name] = cls(sensor_config)

    def read_all(self) -> Dict[str, SensorReading]:
        # Чтение данных со всех активных датчиков, возвращает мапу показаний датчиков.
        readings = {}
        for name, sensor in self._sensors.items():
            try:
                readings[name] = sensor.read()
            except Exception as e:
                print(f"[SensorManager] Ошибка чтения датчика '{name}': {e}")
        return readings

    def get_sensor(self, name: str) -> BaseSensor:
        # Получение датчика по имени.
        return self._sensors.get(name)

    def list_sensors(self) -> List[str]:
        # Возвращает список активных датчиков.
        return list(self._sensors.keys())
