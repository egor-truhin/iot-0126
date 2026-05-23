"""
Шина событий системы.

EventBus реализует простую архитектуру pub/sub.

Основная идея: модули системы не взаимодействуют напрямую, а обмениваются событиями через EventBus.

Архитектура: Publisher - EventBus - Subscribers

Пример: AutomationEngine - публикует событие - LoggerService получает событие - AlertManager получает событие

Преимущества:
- слабая связанность компонентов
- расширяемость системы
- удобное логирование
- централизованная обработка событий
"""

from typing import Callable, List
from app.core.events import Event, Severity


class EventBus:
    """
    Шина событий системы.
    Позволяет:
    - регистрировать обработчики событий;
    - публиковать события;
    - уведомлять подписчиков.
    """
    def __init__(self):
        # Список подписчиков событий
        # Каждый подписчик - функция, принимающая объект Event.
        self._subscribers: List[Callable[[Event], None]] = []

    def subscribe(self, callback: Callable[[Event], None]):
        """
        Регистрация подписчика событий.
        Args: callback - Функция-обработчик события.
        Пример:
            def handler(event):
                print(event.message)

            event_bus.subscribe(handler)
        """
        self._subscribers.append(callback)

    def publish(self, event: Event):
        """
        Публикация события.
        Событие отправляется всем зарегистрированным подписчикам.
        """
        # Отправка события всем подписчикам
        for callback in self._subscribers:
            try:
                callback(event)
            except Exception as e:
                print(f"[EventBus] Ошибка обработчика события: {e}")

    def publish_simple(self, source: str, message: str,
                       severity=Severity.INFO,
                       event_type=None,
                       data: dict = None):
        """
        Упрощенная публикация события.
        Позволяет создавать события без ручного создания объекта Event.

        Args:
            source - Источник события
            message - Текст события
            severity - Уровень важности события
            event_type - Тип события
            data - Дополнительные данные события
        """
        from app.core.events import EventType
        event = Event(
            event_type=event_type or EventType.SYSTEM,
            severity=severity,
            source=source,
            message=message,
            data=data or {},
        )
        self.publish(event)
