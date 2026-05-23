"""
Модуль отображения состояния системы.

отвечает за:
- вывод текущего состояния системы
- отображение показаний датчиков
- отображение состояния устройств
- визуальное выделение аварийных состояний
- отображение статистики датчиков

Пример отображения:

    ============================================================
      Smart Server Room Monitor
    ============================================================

    SENSORS:
      temperature    24.5 celsius
      smoke          12.0 ppm

    DEVICES:
      fan_cooling    ON
      ventilation    off

В будущем модуль может быть расширен:
- Web UI;
- REST API;
- WebSocket dashboard;
- интеграция с мобильными утсройствами.
"""

from datetime import datetime
from typing import Dict
from app.sensors.base_sensor import SensorReading


# ANSI-коды для цветов терминала
GREEN = "\033[32m"
YELLOW = "\033[33m"
RED = "\033[31m"
CYAN = "\033[36m"
BOLD = "\033[1m"
RESET = "\033[0m"
DIM = "\033[2m"


def _color_value(value: float, sensor_name: str, thresholds: dict) -> str:
    """
    Подсветка значения датчика цветом в зависимости от уровня тревоги.

    Цвета:
        GREEN: Нормальное состояние
        YELLOW: Warning
        RED: Critical
        BOLD RED: Emergency

    Args:
        value - Значение датчика.
        sensor_name - Имя датчика.
        thresholds - Пороговые значения датчика.

    Returns: Цветное строковое представление значения.
    """
    level = None
    for lvl in ("emergency", "critical", "warning"):
        if lvl in thresholds and value >= thresholds[lvl]:
            level = lvl
            break

    if level == "emergency":
        return f"{RED}{BOLD}{value}{RESET}"
    elif level == "critical":
        return f"{RED}{value}{RESET}"
    elif level == "warning":
        return f"{YELLOW}{value}{RESET}"
    return f"{GREEN}{value}{RESET}"


def print_status(
    readings: Dict[str, SensorReading],
    device_states: dict,
    stats: Dict[str, dict],
    sensors_config: dict,
    cycle: int,
):
    """
    Вывод состояния системы.

    Отображает:
    - показания датчиков
    - состояние устройств
    - статистику
    - номер цикла системы
    - текущее время

    Args:
        readings - Показания датчиков
        device_states - остояния устройств
        stats - Статистика датчиков
        sensors_config - Конфигурация датчиков
        cycle - Номер текущего цикла системы
    """
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"\n{BOLD}{CYAN}{'='*60}{RESET}")
    print(f"{BOLD}  Smart Server Room Monitor  |  {now}  |  Цикл #{cycle}{RESET}")
    print(f"{BOLD}{CYAN}{'='*60}{RESET}")

    # Показания датчиков
    print(f"\n{BOLD}ДАТЧИКИ:{RESET}")
    for name, reading in readings.items():
        thresholds = sensors_config.get(name, {}).get("thresholds", {})
        if name == "door":
            state_str = f"{YELLOW}ОТКРЫТА{RESET}" if reading.value > 0.5 else f"{GREEN}ЗАКРЫТА{RESET}"
            print(f"  {name:<14} {state_str}")
        else:
            colored = _color_value(reading.value, name, thresholds)
            sensor_stats = stats.get(name)
            stats_str = ""
            if sensor_stats:
                stats_str = f"{DIM}  (avg={sensor_stats['avg']}, max={sensor_stats['max']}){RESET}"
            print(f"  {name:<14} {colored} {reading.unit}{stats_str}")

    # Состояние устройств
    print(f"\n{BOLD}УСТРОЙСТВА:{RESET}")
    for device, state in device_states.items():
        indicator = f"{GREEN}ВКЛ {RESET}" if state else f"{DIM}ВЫКЛ{RESET}"
        print(f"  {device:<20} {indicator}")

    print(f"{DIM}{'─'*60}{RESET}")
