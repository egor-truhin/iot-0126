"""
Контроллер исполнительных устройств.

Модуль управляет:
- охлаждением
- вентиляцией
- сигнализацией
- освещением
- резервным питанием

Основная задача: абстрагировать бизнес-логику от работы с GPIO.

Система автоматизации НЕ управляет GPIO напрямую.

Вместо этого используется DeviceController: automation.enable_cooling() -> GPIO pin 17 = HIGH
"""

from app.gpio.gpio_interface import BaseGPIO


class DeviceController:
    """
    Контроллер устройств серверного помещения.
    Все изменения состояния устройств выполняются только через данный класс.
    """

    def __init__(self, gpio: BaseGPIO, pin_config: dict):
        self._gpio = gpio # Объект GPIO
        self._pins = pin_config # Конфигурация GPIO-пинов
        self._device_states = {}
        self._setup_pins() # Настройка GPIO-пинов

    def _setup_pins(self):
        """
        Инициализация GPIO-пинов устройств.
        """
        for device_name, pin in self._pins.items():
            # Настройка GPIO как OUTPUT
            self._gpio.setup(pin, BaseGPIO.OUTPUT)
            # Начальное состояние устройства - выключено
            self._device_states[device_name] = False

    def _set_device(self, device_name: str, state: bool):
        """
        Изменение состояния устройства.

        Args:
        device_name - Имя устройства
        state: True - включено, False - выключено
        """
        # Получение GPIO-пина устройства
        pin = self._pins.get(device_name)
        # Проверка существования устройства
        if pin is None:
            raise ValueError(f"Неизвестное устройство: {device_name}")

        # Запись состояния в GPIO
        self._gpio.write(pin, BaseGPIO.HIGH if state else BaseGPIO.LOW)

        # Сохранение состояния устройства
        self._device_states[device_name] = state

    # ========================================================
    # Система охлаждения
    # ========================================================

    def enable_cooling(self):
        """
        Включение системы охлаждения.
        """
        self._set_device("fan_cooling", True)

    def disable_cooling(self):
        """
        Выключение системы охлаждения.
        """
        self._set_device("fan_cooling", False)

    def set_cooling(self, state: bool):
        """
        Установка состояния системы охлаждения.

        state: True — включить, False — выключить
        """
        self._set_device("fan_cooling", state)

    # ========================================================
    # Система вентиляции
    # ========================================================

    def enable_ventilation(self):
        """
        Включение вентиляции.
        """
        self._set_device("fan_ventilation", True)

    def disable_ventilation(self):
        """
        Выключение вентиляции.
        """
        self._set_device("fan_ventilation", False)

    # ========================================================
    # Система сигнализации
    # ========================================================

    def enable_alarm(self):
        """
        Включение аварийной сигнализации
        """
        self._set_device("alarm_buzzer", True)
        self._set_device("alarm_led_red", True)

    def disable_alarm(self):
        """
        Выключение аварийной сигнализации.
        """
        self._set_device("alarm_buzzer", False)
        self._set_device("alarm_led_red", False)

    def set_warning_led(self, state: bool):
        """
        Управление предупреждающим индикатором.

        state: True — включить, False — выключить
        """
        self._set_device("alarm_led_yellow", state)

    # ========================================================
    # Резервное питание
    # ========================================================

    def enable_backup_power(self):
        """
        Включение резервного питания.
        """
        self._set_device("backup_power", True)

    def disable_backup_power(self):
        """
        Выключение резервного питания.
        """
        self._set_device("backup_power", False)

    # ========================================================
    # Освещение
    # ========================================================

    def set_lights(self, state: bool):
        """
        Управление освещением.

        state: True — включить, False — выключить
        """
        self._set_device("lights", state)

    # ========================================================
    # Получение состояния устройств
    # ========================================================

    def get_state(self, device_name: str) -> bool:
        """
        Получение состояния устройства
        """
        return self._device_states.get(device_name, False)

    def get_all_states(self) -> dict:
        """
        Получение состояния всех устройств.
        """
        return dict(self._device_states)

    def shutdown_all(self):
        """
        Аварийное отключение устройств.

        Все устройства выключаются, кроме аварийной сигнализации.
        """
        for device in self._device_states:
            # Сигнализация остается активной
            if "alarm" in device:
                continue
            self._set_device(device, False)
