"""
Загрузчик конфигурации системы.

Модуль отвечает за:
- чтение YAML-конфигурации
- загрузку настроек системы
- предоставление доступа к конфигурации

Конфигурация хранится в: config.yaml

Использование конфигурационного файла позволяет:
- изменять параметры системы без изменения кода
- настраивать датчики
- изменять GPIO-конфигурацию
- управлять автоматизацией

"""


import yaml
from pathlib import Path


def load_config(config_path: str = None) -> dict:
    """
    Загрузка конфигурации из YAML-файла.
    Args:
        config_path:
            Путь к конфигурационному файлу.
            Если не указан - используется config/config.yaml.

    Returns: dict - Загруженная конфигурация системы

    Raises: FileNotFoundError - Если файл конфигурации не найден
    """
    if config_path is None:
        # Корневая директория проекта
        base_dir = Path(__file__).parent.parent.parent
        config_path = base_dir / "config" / "config.yaml"

    config_path = Path(config_path)
    if not config_path.exists():
        raise FileNotFoundError(f"Файл конфигурации не найден: {config_path}")

    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    return config


def get_sensor_config(config: dict, sensor_name: str) -> dict:
    """
    Получение конфигурации датчика
    """
    return config.get("sensors", {}).get(sensor_name, {})


def get_gpio_config(config: dict) -> dict:
    """
    Получение конфигурации GPIO
    """
    return config.get("gpio", {})


def get_logging_config(config: dict) -> dict:
    """
    Получение конфигурации логирования
    """
    return config.get("logging", {})


def get_automation_rules(config: dict) -> list:
    """
    Получение правил автоматизации
    """
    return config.get("automation", {}).get("rules", [])
