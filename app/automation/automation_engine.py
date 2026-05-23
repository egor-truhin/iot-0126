"""
Модуль автоматизации системы.

AutomationEngine является центральным компонентом системы мониторинга.

Основные задачи:
- анализ показаний датчиков
- проверка пороговых значений
- управление исполнительными устройствами
- генерация уведомлений
- публикация событий системы

Архитектура: Sensors - AutomationEngine - DeviceController - GPIO

Пример работы:
 - Температура > critical
 - Включение охлаждения
 - Включение вентиляции
 - Генерация события

AutomationEngine не работает с GPIO напрямую.
Взаимодействие выполняется через DeviceController.
"""

from typing import Dict
from app.sensors.base_sensor import SensorReading
from app.gpio.device_controller import DeviceController
from app.alerts.alert_manager import AlertManager
from app.core.events import Event, Severity, EventType
from app.core.event_bus import EventBus


class AutomationEngine:
    """
    Система автоматизации серверного помещения.

    Отвечает за:
    - анализ показаний датчиков
    - принятие решений
    - управление оборудованием
    - запуск аварийных сценариев

    Логика системы построена на:
    - пороговых значениях
    - текущем состоянии устройств
    - событиях системы
    """

    def __init__(
        self,
        device_controller: DeviceController,
        alert_manager: AlertManager,
        event_bus: EventBus,
    ):
        """
        Инициализация системы автоматизации.

        Args:
        - device_controller - Контроллер исполнительных устройств
        - alert_manager - Система уведомлений
        - event_bus - Шина событий системы
        """
        self._devices = device_controller
        self._alerts = alert_manager
        self._bus = event_bus

        # Текущее состояние устройств
        # Используется для:
        # - предотвращения лишних GPIO-операций
        # - отслеживания изменений состояния
        # - генерации событий только при изменениях
        self._cooling_active = False
        self._ventilation_active = False
        self._alarm_active = False
        self._warning_led_active = False

    def process(self, readings: Dict[str, SensorReading]):
        """
        Обработка показаний датчиков.
        Метод:
        1. Анализирует значения датчиков
        2. Проверяет превышение порогов
        3. Генерирует уведомления
        4. Управляет устройствами
        5. Публикует события системы
        Args:  readings - Словарь показаний датчиков.
        Пример:
            {
                "temperature": SensorReading(...),
                "smoke": SensorReading(...),
            }
        """
        # Обработка каждого датчика
        for sensor_name, reading in readings.items():

            # Получение объекта датчика
            sensor = self._get_sensor_obj(sensor_name)
            if sensor is None:
                continue

            # Проверка пороговых значений
            threshold_level = sensor.check_threshold(reading.value)

            # Если превышен порог - создаем уведомление
            if threshold_level:
                self._alerts.check_and_alert(
                    sensor_name, reading.value, reading.unit, threshold_level
                )
            else:
                # Если значение вернулось в норму - сбрасываем активные предупреждения
                for level in ("warning", "critical", "emergency"):
                    self._alerts.clear_alert(sensor_name, level)

            # Обработка логики автоматизации
            if sensor_name == "temperature":
                self._handle_temperature(threshold_level)
            elif sensor_name == "smoke":
                self._handle_smoke(threshold_level, reading.value)
            elif sensor_name == "door":
                self._handle_door(reading.value)
            elif sensor_name == "humidity":
                self._handle_humidity(threshold_level)

    def _handle_temperature(self, level):
        """
        Обработка состояния температуры.

        Логика:
        - warning включается - охлаждение
        - critical/emergency - ключается охлаждение, вентиляция и warning LED
        - normal - устройства отключаются
        """
        if level in ("critical", "emergency"):
            self._set_cooling(True)
            self._set_ventilation(True)
            self._set_warning_led(True)
        elif level == "warning":
            self._set_cooling(True)
            self._set_ventilation(False)
            self._set_warning_led(True)
        else:
            self._set_cooling(False)
            self._set_ventilation(False)
            self._set_warning_led(False)

    def _handle_smoke(self, level, value):
        """
        Обработка датчика дыма.

        Логика:
        - warning - включается вентиляция
        - critical/emergency - включается аварийная сигнализация
        - normal - сигнализация отключается
        """
        if level in ("critical", "emergency"):
            if not self._alarm_active:
                self._devices.enable_alarm()
                self._alarm_active = True
                self._publish_device_event("alarm", True, f"Smoke level {value:.1f} ppm")
        elif level == "warning":
            self._set_ventilation(True)
        else:
            if self._alarm_active:
                self._devices.disable_alarm()
                self._alarm_active = False
                self._publish_device_event("alarm", False, "Smoke cleared")

    def _handle_door(self, value):
        """
        Обработка состояния двери
        """
        is_open = value > 0.5
        if is_open:
            self._alerts.check_and_alert("door", value, "open", "warning")
        else:
            self._alerts.clear_alert("door", "warning")

    def _handle_humidity(self, level):
        """
        Обработка уровня влажности.

        При превышении порога включается вентиляция.
        """
        if level in ("critical", "warning"):
            self._set_ventilation(True)

    def _set_cooling(self, state: bool):
        """
        Управление системой охлаждения.
        Изменение выполняется только при изменении состояния, чтобы избежать лишних GPIO-операций.
        """
        if state != self._cooling_active:
            self._cooling_active = state
            if state:
                self._devices.enable_cooling()
            else:
                self._devices.disable_cooling()
            self._publish_device_event("fan_cooling", state)

    def _set_ventilation(self, state: bool):
        """
        Управление вентиляцией.
        """
        if state != self._ventilation_active:
            self._ventilation_active = state
            if state:
                self._devices.enable_ventilation()
            else:
                self._devices.disable_ventilation()
            self._publish_device_event("fan_ventilation", state)

    def _set_warning_led(self, state: bool):
        """
        Управление warning LED.
        """
        if state != self._warning_led_active:
            self._warning_led_active = state
            self._devices.set_warning_led(state)
            self._publish_device_event("alarm_led_yellow", state)

    def _publish_device_event(self, device: str, state: bool, note: str = ""):
        """
        Публикация события изменения состояния устройства.

        Используется для:
        - логирования
        - мониторинга
        - системы уведомлений
        - отображения статуса

        Args:
            device - Имя устройства
            state - Состояние устройства
            note - Дополнительная информация
        """
        status = "включено" if state else "выключено"
        message = f"Устройство {device} {status}"
        if note:
            message += f" ({note})"

        event = Event(
            event_type=EventType.DEVICE_STATE_CHANGE,
            severity=Severity.INFO,
            source="automation",
            message=message,
            data={"device": device, "state": state},
        )
        self._bus.publish(event)

    def _get_sensor_obj(self, sensor_name: str):
        """
        Получение объекта датчика
        """
        return self._sensor_manager.get_sensor(sensor_name) if hasattr(self, "_sensor_manager") else None

    def set_sensor_manager(self, sensor_manager):
        """
        Установка SensorManager.
        Выполняется после создания объекта, чтобы избежать циклической зависимости.
        """
        self._sensor_manager = sensor_manager
