# Smart Server Room Monitor

> Предмет: ```Современная технология "интернет вещей"```  
> Тема: ```Интеллектуальная система мониторинга и управления инфраструктурой серверного помещения.```   
> Исполнитель: ```Трухин Егор РИС-23-1бз```  
---

## Стэк
> - Debian 12 (debian:bookworm-slim)
> - Python 3.14.5
> - Docker Desktop для Windows 4.74.0
> - Docker 29.4.3

---
## Старт
### Через Docker (для Windows)

```bash
docker-compose up --build
```

Логи будут сохраняться в папку `logs/` на хосте.

### Локально (Linux / WSL)

```bash
pip install -r requirements.txt
python3 main.py
```

### Запуск тестов

```bash
pytest -v
```
---

## Описание системы

Тему выбрал с перспективой на расширение, так как в следующих семестрах будут связанные дисциплины на усложнение проекта.  
Эмулирует GPIO через файловую систему — запускается без реального железа.  
Постарался сделать максимально модульно, чтобы фэйковые "файловые датчики" можно было подменить на реальные.  
Также добавил возможность настройки через конфиг.  

1. Что делает система:
   - Следит за температурой, влажностью, задымлением, вибрацией и состоянием двери комнаты
   - Включает охлаждение или вентиляцию
   - Отправляет предупреждения при перегреве
   - Ведёт журнал событий
   - Хранит логи

2. Основные штуки
    - Конфиг 
    - Sensors - Датчики, источник данных (temperature, humidity, smoke ...)
    - GPIO devices - Исполнительные устройства (fan, buzzer, led)
    - Event Bus - обработчик событий
    - Небольшая автоматизация принятия решений
    - Alerts - уведомления
    - Логирование
    - Сбор статистики
    - Тесты

3. Цикл работы (в принципе, подробный цикл можно глянуть в main.py):
   - Прочитать датчики
   - Проанализировать состояние
   - Выполнить действия
   - Записать лог
   - sleep()


## Архитектура

```
smart-server-room/
├── main.py                  # Точка входа, сборка всех модулей
├── config/
│   └── config.yaml          # Конфигурация (пороги, GPIO, логи)
│
├── app/
│   ├── core/
│   │   ├── config_loader.py # Загрузка YAML конфига
│   │   ├── events.py        # Типы событий, датаклассы
│   │   └── event_bus.py     # Шина событий (pub/sub)
│   │
│   ├── sensors/
│   │   ├── base_sensor.py       # Абстрактный класс датчика
│   │   ├── ..._sensor.py        # Эмуляторы всех датчиков
│   │   └── sensor_manager.py    # Управляет набором датчиков
│   │
│   ├── gpio/
│   │   ├── gpio_interface.py    # BaseGPIO + FilesystemGPIO
│   │   └── device_controller.py # Управление устройствами
│   │
│   ├── services/
│   │   ├── logger_service.py    # Запись логов в файлы
│   │   └── stats_service.py     # Статистика по датчикам
│   │
│   ├── alerts/
│   │   └── alert_manager.py     # Алерты с cooldown
│   │
│   ├── automation/
│   │   └── automation_engine.py # Правила автоматизации
│   │
│   └── api/
│       └── status_display.py    # Вывод статуса в консоль
│
├── tests/
│   ├── test_core.py
│   ├── test_sensors.py
│   ├── test_gpio.py
│   └── test_services.py
│
├── logs/                    # Создаётся автоматически
├── Dockerfile
├── docker-compose.yml
└── pyproject.toml           # Конфиг для тестов
```
---

## Модули

### core/

**`config_loader.py`** — читает `config.yaml` через PyYAML.  
Все настройки системы (пороги, интервалы, пины) берутся отсюда.

**`events.py`** — типы событий (`EventType`) и уровни серьёзности (`Severity`).
Датакласс `Event` — основная единица коммуникации между модулями.

**`event_bus.py`** — простая шина событий (pub/sub).  
Модули подписываются через `subscribe(callback)`, публикуют через `publish(event)`.
Это развязывает зависимости: датчик не знает о логгере, автоматизация не знает об алертах.

---

### sensors/

**`base_sensor.py`** — абстрактный класс `BaseSensor` с методом `read() -> SensorReading`.
Чтобы подключить реальный датчик — создаем подкласс и переопределяем `read()`.

**`..._sensor.py`** — эмуляторы:
- `EmulatedTemperatureSensor` — дрейф + шум + редкие спайки
- `EmulatedHumiditySensor` — плавные колебания влажности
- `EmulatedSmokeSensor` — базовый фон + редкие выбросы
- `EmulatedVibrationSensor` — слабые вибрации + редкие всплески
- `EmulatedDoorSensor` — случайное открытие/закрытие двери

**`sensor_manager.py`** — создаёт датчики по конфигу и читает их все за один вызов `read_all()`.
Реестр `SENSOR_REGISTRY` — мапа `имя -> класс`. Чтобы заменить эмулятор реальным датчиком,
нужно только поменять запись в реестре.

---

### gpio/

**`gpio_interface.py`**:
- `BaseGPIO` — абстракция с методами `setup()`, `write()`, `read()`, `cleanup()`
- `FilesystemGPIO` — реализация через файловую систему: каждый пин — файл `/tmp/gpio_emulation/pin_N`
  со значением `"0"` или `"1"`. Можно смотреть состояние пинов командой `cat /tmp/gpio_emulation/pin_17`.

**`device_controller.py`** — высокоуровневый контроллер устройств.  
Методы вида `enable_cooling()`, `enable_alarm()`, `shutdown_all()`.  
Не работает с пинами напрямую.

---

### services/

**`logger_service.py`** — подписывается на event_bus и пишет события в файлы:
- `logs/events.log` — все события
- `logs/errors.log` — только WARNING и выше
Использует `RotatingFileHandler` — файлы не вырастают бесконечно.

**`stats_service.py`** — хранит последнюю историю показаний (последние N значений),  
считает min/max/avg/last для каждого датчика.

---

### alerts/

**`alert_manager.py`** — принимает информацию о нарушении порога, публикует событие в шину.
Cooldown (по умолчанию 60 секунд) не даёт спамить одним и тем же алертом.
Уровни: `warning → WARNING`, `critical → CRITICAL`, `emergency → EMERGENCY`.

---

### automation/

**`automation_engine.py`** — основная логика автоматизации:
- Температура ≥ WARNING → включить охлаждение
- Температура ≥ CRITICAL → охлаждение + вентиляция + жёлтый LED
- Задымление ≥ CRITICAL → включить сирену
- Дверь открыта → предупреждение
- Показатели вернулись в норму → выключить устройства

---

### api/

**`status_display.py`** — печатает в терминал таблицу статуса с цветовой индикацией:
- зелёный — норма
- жёлтый — WARNING
- красный — CRITICAL/EMERGENCY

---

## Конфигурация

Файл `config.yaml`

---

## Эмуляция GPIO

В режиме эмуляции состояние каждого пина хранится в файле:

```
/tmp/gpio_emulation/
  pin_17        # "1" = HIGH, "0" = LOW
  pin_17_mode   # "OUT"
  pin_22
  pin_22_mode
  ...
```

Во время работы системы можно смотреть состояние пинов:

```bash
cat /tmp/gpio_emulation/pin_17    # 0 или 1
watch -n1 cat /tmp/gpio_emulation/pin_22
```

---

## Как перенести на реальное железо

1. Создать класс `RealGPIO(BaseGPIO)` в `app/gpio/gpio_interface.py`
   с реализацией через `RPi.GPIO` или `gpiozero`
2. В `main.py` заменить `FilesystemGPIO(...)` на `RealGPIO()`
3. Для каждого реального датчика создать класс в `app/sensors/`,  
   унаследовав от `BaseSensor`, и зарегистрировать в `SENSOR_REGISTRY`

Остальной код менять не нужно.

---

## Логи

```
logs/
  events.log     # Все события: показания, смена состояний, алерты
  errors.log     # Только WARNING и выше
```

Временно исключил директорию логов из `.gitignore`, теперь можно посмотреть в файлах

Пример строки лога:
```
[2025-01-15 14:23:05] [CRITICAL] [THRESHOLD_BREACH] temperature_sensor: TEMPERATURE threshold breach: 37.42 celsius [CRITICAL] | data={'value': 37.42, 'unit': 'celsius', 'level': 'critical'}
```

Скрины:
- логи и эмуляция проинициализировались
![img](img/logs_n_file-sensors.png)  
  
- в консоль тоже сыпет  
![img](img/display_status_bash.png)  
  ![img](img/display_status_docker_console.png)

---

## Тесты

```bash
pytest -v                        # все тесты
pytest tests/test_sensors.py -v  # только датчики
pytest --tb=short                # краткий вывод ошибок
```

Покрытие:
- `test_core.py` — Event, EventBus, config_loader
- `test_sensors.py` — все датчики, SensorManager
- `test_gpio.py` — FilesystemGPIO, DeviceController
- `test_services.py` — AlertManager, StatsService

Результаты:  
![img](img/green_tests.png)
