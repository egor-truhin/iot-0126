"""
Сервис логирования системы.

LoggerService отвечает за:
- запись событий системы в лог-файлы
- разделение обычных и аварийных событий
- ротацию логов
- сохранение статистики системы

Используются два основных лог-файла:
    events.log - Все события системы
    errors.log - Только WARNING и выше

Архитектура: EventBus - LoggerService - log files

LoggerService подписывается на EventBus и автоматически сохраняет события системы.
"""


import json
import logging
import logging.handlers
import os
from pathlib import Path
from datetime import datetime

from app.core.events import Event, Severity


class LoggerService:
    """
    Сервис логирования системы.

    Выполняет:
    - запись событий
    - запись ошибок
    - ротацию логов
    - сохранение статистики
    """

    def __init__(self, logging_config: dict):
        """
        Инициализация системы логирования.

        Args:
            logging_config - Конфигурация логирования из config.yaml.
        """

        # Конфигурация логирования
        self._config = logging_config
        # Директория хранения логов
        log_dir = Path(logging_config.get("directory", "logs"))
        # Создание директории при необходимости
        log_dir.mkdir(parents=True, exist_ok=True)

        # Максимальный размер лог-файла
        max_bytes = logging_config.get("max_file_size_mb", 10) * 1024 * 1024
        # Количество резервных файлов логов
        backup_count = logging_config.get("backup_count", 5)

        # Логгер всех событий
        self._event_logger = self._make_logger(
            name="events",
            filepath=log_dir / logging_config.get("events_file", "events.log"),
            max_bytes=max_bytes,
            backup_count=backup_count,
            level=logging.INFO,
        )

        # Логгер ошибок и предупреждений
        self._error_logger = self._make_logger(
            name="errors",
            filepath=log_dir / logging_config.get("errors_file", "errors.log"),
            max_bytes=max_bytes,
            backup_count=backup_count,
            level=logging.WARNING,
        )

    def _make_logger(self, name, filepath, max_bytes, backup_count, level):
        """
        Создание и настройка логгера
        Args:
            name - Имя логгера.
            filepath - Путь к лог-файлу.
            max_bytes - Максимальный размер лог-файла.
            backup_count - Количество резервных файлов.
            level - Уровень логирования.
        """
        # Получение логгера
        logger = logging.getLogger(name)
        # Установка уровня логирования
        logger.setLevel(level)

        # Защита от дублирования handlers
        # Без этой проверки при повторной инициализации логгера сообщения будут записываться несколько раз
        if not logger.handlers:
            # Создание rotating handler
            # Автоматически создает новые лог-файлы, сли текущий файл превышает max_bytes
            handler = logging.handlers.RotatingFileHandler(
                filepath,
                maxBytes=max_bytes,
                backupCount=backup_count,
                encoding="utf-8",
            )

            # Установка уровня handler
            handler.setLevel(level)

            # Формат записи логов
            handler.setFormatter(logging.Formatter("%(message)s"))

            # Подключение handler к логгеру
            logger.addHandler(handler)

        return logger

    def log_event(self, event: Event):
        """
        Запись события в лог-файлы
        """
        line = event.to_log_string()

        self._event_logger.info(line)

        # WARNING и выше - дополнительно записываются в errors.log
        if event.severity in (Severity.WARNING, Severity.CRITICAL, Severity.EMERGENCY):
            self._error_logger.warning(line)

    def log_stats(self, stats: dict):
        """
        Запись статистики системы в лог
        """
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"[{ts}] [INFO] [STATS] system: {json.dumps(stats)}"
        self._event_logger.info(line)
