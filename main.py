"""
main.py — точка входа приложения.

Файл:
- загружает конфигурацию;
- инициализирует все подсистемы;
- запускает основной цикл мониторинга;
- обрабатывает корректное завершение работы.
"""

import time
import signal

from app.core.config_loader import load_config
from app.core.event_bus import EventBus
from app.core.events import Event, Severity, EventType

from app.sensors.sensor_manager import SensorManager
from app.gpio.gpio_interface import FilesystemGPIO
from app.gpio.device_controller import DeviceController
from app.services.logger_service import LoggerService
from app.services.stats_service import StatsService
from app.alerts.alert_manager import AlertManager
from app.automation.automation_engine import AutomationEngine
from app.api.status_display import print_status


def main():
    print("Стартуем Smart Server Room Monitor...")

    # Загрузка конфигурации
    config = load_config()
    system_cfg = config["system"]
    poll_interval = system_cfg.get("poll_interval", 5)  # Интервал между циклами опроса датчиков

    # Инициализация шины событий
    # EventBus используется для обмена событиями между компонентами системы.
    # Например:
    # - система логирования получает события
    # - система уведомлений реагирует на аварии
    event_bus = EventBus()

    # Инициализация системы логирования и подписка на все события системы
    logger_service = LoggerService(config["logging"])
    event_bus.subscribe(lambda event: logger_service.log_event(event))

    # Вывод событий в консоль
    # События SENSOR_READ не выводятся, чтобы избежать спама в терминале.
    def console_log(event: Event):
        if event.event_type != EventType.SENSOR_READ:
            print(f"  → {event.to_log_string()}")
    event_bus.subscribe(console_log)

    # Инициализация GPIO
    # GPIO эмулируется через файловую систему
    # Вместо реальных GPIO-пинов Raspberry Pi используются файлы в директории: /tmp/gpio_emulation
    gpio_cfg = config["gpio"]
    gpio = FilesystemGPIO(gpio_cfg.get("emulation_path", "/tmp/gpio_emulation"))

    # Контроллер датчиков: вентиляторы, сигнализация, освещение и т.д.
    devices = DeviceController(gpio, gpio_cfg["pins"])

    # Инициализация датчиков
    sensor_manager = SensorManager(config["sensors"])

    # Инициализация системы уведомлений
    alert_manager = AlertManager(event_bus, config.get("alerts", {}))

    # Инициализация системы автоматизации
    # AutomationEngine анализирует показания датчиков и принимает решения:
    # - включить охлаждение
    # - активировать тревогу
    # - отключить устройства и т.д.
    automation = AutomationEngine(
        device_controller=devices,
        alert_manager=alert_manager,
        event_bus=event_bus,
    )
    automation.set_sensor_manager(sensor_manager)

    # Инициализация сервиса статистики
    stats_service = StatsService(history_size=100)

    # Событие запуска системы
    event_bus.publish(Event(
        event_type=EventType.SYSTEM,
        severity=Severity.INFO,
        source="main",
        message=f"Система запущена | интервал опроса={poll_interval}с | датчики={sensor_manager.list_sensors()}"
    ))

    # Обработка корректного завершения работы
    running = True

    def handle_shutdown(sig, frame):
        nonlocal running
        print("\nЯ отрубаюсь...")
        running = False

    # Обработка Ctrl+C и остановки контейнера
    signal.signal(signal.SIGINT, handle_shutdown)
    signal.signal(signal.SIGTERM, handle_shutdown)

    # Основной цикл системы
    cycle = 0
    while running:
        cycle += 1

        # Чтение данных со всех датчиков
        readings = sensor_manager.read_all()

        # Обновление статистики
        stats_service.record(readings)

        # Анализ состояния и выполнение автоматизации
        automation.process(readings)

        # Вывод текущего состояния системы
        print_status(
            readings=readings,
            device_states=devices.get_all_states(),
            stats=stats_service.get_all_stats(),
            sensors_config=config["sensors"],
            cycle=cycle,
        )

        # Периодическая запись статистики в лог
        if cycle % 10 == 0:
            logger_service.log_stats(stats_service.get_all_stats())

        time.sleep(poll_interval)

    # Завершение работы системы
    devices.shutdown_all() # Отключение всех устройств
    gpio.cleanup() # Очистка GPIO

    # Событие остановки системы
    event_bus.publish(Event(
        event_type=EventType.SYSTEM,
        severity=Severity.INFO,
        source="main",
        message="Все ок!",
    ))
    print("Пока :)")


if __name__ == "__main__":
    main()
