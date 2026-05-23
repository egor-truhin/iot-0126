# Debian Bookworm - современный Debian 12
# очень близок к Raspberry Pi OS (slim - облегчённая версия, меньше размер)

FROM debian:bookworm-slim

# Установка Python и минимально необходимых утилит
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 \
    python3-pip \
    python3-venv \
    && rm -rf /var/lib/apt/lists/*

# Рабочая директория приложения
WORKDIR /app

# Копирование файла зависимостей и их установка
COPY requirements.txt .
RUN pip3 install --no-cache-dir --break-system-packages -r requirements.txt

# Копирование проекта в контейнер
COPY . .

# Создание директорий для логов и данных
RUN mkdir -p logs data

# Путь для эмуляции GPIO через файловую систему
ENV GPIO_EMULATION_PATH=/tmp/gpio_emulation

# Команда запуска приложения
CMD ["python3", "main.py"]
