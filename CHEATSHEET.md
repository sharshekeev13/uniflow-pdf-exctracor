# Шпаргалка - Schedule PDF Converter

## Быстрый старт

```bash
# 1. Активируйте виртуальное окружение
source venv/bin/activate

# 2. Запустите сервер
python main.py

# 3. Откройте браузер
open http://localhost:8000
```

## Команды

### Установка и запуск

```bash
# Автоматическая установка и запуск
./dev.sh

# Ручная установка
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Запуск сервера
python main.py
```

### Тестирование API

```bash
# Python клиент
python test_client.py schedule.pdf

# cURL
curl -X POST http://localhost:8000/upload \
  -F "file=@schedule.pdf"

# Health check
curl http://localhost:8000/health
```

### Docker

```bash
# Запуск с Docker Compose
docker-compose up -d

# Просмотр логов
docker-compose logs -f

# Остановка
docker-compose down

# Пересборка
docker-compose up --build
```

## Полезные URL

| URL | Описание |
|-----|----------|
| http://localhost:8000 | Веб-интерфейс |
| http://localhost:8000/docs | Swagger UI |
| http://localhost:8000/redoc | ReDoc |
| http://localhost:8000/health | Health check |

## Структура ответа API

```json
{
  "success": true,
  "message": "PDF успешно обработан",
  "statistics": {
    "total": 45,
    "by_day": {...},
    "days": [...]
  },
  "items": [
    {
      "Wochentag": "Montag",
      "VeranstaltungCode": "INF101",
      "Veranstaltung": "Название курса",
      "Zyklus": "wöch.",
      "Anfang": "09:00",
      "Ende": "10:30",
      "Raum": "A-204",
      "Dozent": "Prof. Schmidt"
    }
  ]
}
```

## Коды ошибок

| Код | Описание |
|-----|----------|
| 200 | Успешно |
| 400 | Неверный формат файла |
| 413 | Файл слишком большой (> 10 MB) |
| 500 | Ошибка сервера |

## Отладка

```bash
# Проверка импорта
source venv/bin/activate
python3 -c "from main import app; print('OK')"

# Просмотр логов (в режиме разработки)
# Логи выводятся в консоль автоматически

# Проверка зависимостей
pip list | grep -E "fastapi|uvicorn|pdfplumber"
```

## Быстрое тестирование

```python
import requests

# Загрузка файла
files = {'file': open('schedule.pdf', 'rb')}
response = requests.post('http://localhost:8000/upload', files=files)
data = response.json()

print(f"Найдено: {data['statistics']['total']} занятий")
```

## Остановка сервера

- `Ctrl+C` в терминале
- Или: `docker-compose down` (для Docker)
