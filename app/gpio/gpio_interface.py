"""
Интерфейс GPIO системы.

Модуль содержит:
- BaseGPIO — базовый интерфейс GPIO
- FilesystemGPIO — эмуляцию GPIO через файловую систему

Основная идея: основная логика системы не зависит от конкретной аппаратной платформы.

Это позволяет:
- запускать систему без Raspberry Pi;
- тестировать проект в Linux/Docker;
- легко переносить систему на реальное железо.

Для реального Raspberry Pi достаточно реализовать новый класс:

    class RaspberryGPIO(BaseGPIO): ...

"""


from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict


class BaseGPIO(ABC):
    """
    Абстрактный интерфейс GPIO.
    Определяет единый набор методов для работы с GPIO независимо от платформы.
    Все реализации GPIO должны наследоваться от BaseGPIO.
    """

    # Режимы работы GPIO
    OUTPUT = "OUT"
    INPUT = "IN"

    # Логические состояния GPIO
    HIGH = 1
    LOW = 0

    @abstractmethod
    def setup(self, pin: int, mode: str):
        """
        Настройка режима GPIO-пина.
        Args:
            pin: Номер GPIO-пина.
            mode: Режим работы - INPUT или OUTPUT.
        """
        pass

    @abstractmethod
    def write(self, pin: int, value: int):
        """
        Запись значения в GPIO-пин.
        Args:
            pin: Номер GPIO-пина.
            value:  HIGH (1) или LOW (0).
        """
        pass

    @abstractmethod
    def read(self, pin: int) -> int:
        """
        Чтение состояния GPIO-пина.
        Args:
            pin: Номер GPIO-пина.

        Returns: HIGH (1) или LOW (0).
        """
        pass

    @abstractmethod
    def cleanup(self):
        """
        Освобождение GPIO-ресурсов
        """
        pass


class FilesystemGPIO(BaseGPIO):
    """
    Эмуляция GPIO через файловую систему Linux.

    Каждый GPIO-пин представлен файлом: /tmp/gpio_emulation/pin_<номер>
    Пример: pin_17

    Содержимое файла:
        "1" — HIGH
        "0" — LOW

    Дополнительно создается файл режима: pin_17_mode
    """

    def __init__(self, emulation_path: str = "/tmp/gpio_emulation"):
        self._path = Path(emulation_path)
        self._path.mkdir(parents=True, exist_ok=True)
        self._modes: Dict[int, str] = {} # Мапа режимов GPIO-пинов
        self._states: Dict[int, int] = {} # Мапа состояний GPIO-пинов

    def _pin_file(self, pin: int) -> Path:
        """
        Формирует путь к файлу GPIO-пина.
        """
        return self._path / f"pin_{pin}"

    def setup(self, pin: int, mode: str):
        """
        Настройка GPIO-пина.
        Args:
            pin: Номер GPIO-пина.
            mode: INPUT или OUTPUT.
        """
        # Сохранение режима пина
        self._modes[pin] = mode
        self._states[pin] = 0
        # Создание файла состояния GPIO
        self._pin_file(pin).write_text("0")
        # Создание файла режима GPIO
        (self._path / f"pin_{pin}_mode").write_text(mode)

    def write(self, pin: int, value: int):
        """
        Запись значения в GPIO-пин.
        """
        if self._modes.get(pin) != self.OUTPUT:
            raise ValueError(f"GPIO-пин {pin} не настроен как OUTPUT")
        self._states[pin] = value
        self._pin_file(pin).write_text(str(value))

    def read(self, pin: int) -> int:
        """
        Чтение состояния GPIO-пина
        """
        pin_file = self._pin_file(pin)
        if pin_file.exists():
            content = pin_file.read_text().strip()
            return int(content) if content in ("0", "1") else 0
        return self._states.get(pin, 0)

    def cleanup(self):
        """
        Сброс всех GPIO-пинов в LOW
        """
        for pin in self._states:
            self._pin_file(pin).write_text("0")
            self._states[pin] = 0

    def dump_state(self) -> Dict[int, int]:
        """
        Возвращает состояние всех GPIO-пинов.

        Используется:
        - для отображения статуса
        - для отладки
        - для мониторинга системы

        Returns: Dict[int, int] - мапа состояний GPIO.
        """
        return dict(self._states)
