# Многоэтапная сборка для минимального размера образа
FROM python:3.11-slim as builder

# Установка зависимостей для сборки
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Копируем requirements
COPY requirements.txt .

# Устанавливаем зависимости
RUN pip install --user --no-cache-dir -r requirements.txt

# Финальный образ
FROM python:3.11-slim

# Метаданные
LABEL maintainer="your-email@example.com"
LABEL description="Schedule PDF Converter API"

# Создаем пользователя для безопасности
RUN useradd -m -u 1000 appuser

# Рабочая директория
WORKDIR /app

# Копируем установленные пакеты из builder
COPY --from=builder /root/.local /home/appuser/.local

# Копируем приложение
COPY --chown=appuser:appuser main.py .
COPY --chown=appuser:appuser schedule_parser.py .
COPY --chown=appuser:appuser index.html .

# Создаем директорию для временных файлов
RUN mkdir -p /tmp/uploads && chown appuser:appuser /tmp/uploads

# Переключаемся на непривилегированного пользователя
USER appuser

# Добавляем локальный bin в PATH
ENV PATH=/home/appuser/.local/bin:$PATH

# Открываем порт
EXPOSE 8000

# Healthcheck
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8000/health', timeout=2)"

# Запуск приложения
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
