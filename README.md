# Schedule PDF Converter API

FastAPI приложение для конвертации расписаний занятий из PDF в JSON формат.

## Особенности

- Асинхронная обработка PDF файлов
- Валидация входных данных
- Подробное логирование
- Обработка ошибок
- API документация (Swagger/OpenAPI)
- Статистика по обработанным данным

## Требования

- Python 3.8 или выше
- pip

## Установка

### 1. Создайте виртуальное окружение

```bash
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# или
venv\Scripts\activate  # Windows
```

### 2. Установите зависимости

```bash
pip install -r requirements.txt
```

## Запуск

### Быстрый запуск (скрипт для разработки)

```bash
./dev.sh
```

Этот скрипт автоматически:
- Проверит наличие Python
- Создаст виртуальное окружение
- Установит зависимости
- Запустит сервер

### Ручной запуск

#### Режим разработки (с автоперезагрузкой)

```bash
python main.py
```

#### Продакшн режим

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Docker

#### Сборка и запуск через Docker Compose

```bash
docker-compose up --build
```

#### Только сборка образа

```bash
docker build -t schedule-pdf-converter .
```

#### Запуск контейнера

```bash
docker run -d -p 8000:8000 --name schedule-api schedule-pdf-converter
```

Сервер будет доступен по адресу: `http://localhost:8000`

## API Endpoints

### GET `/`
Информация об API

### GET `/health`
Проверка здоровья сервиса

### POST `/upload`
Загрузка и обработка PDF файла с расписанием

**Параметры:**
- `file` (multipart/form-data) - PDF файл

**Пример ответа:**
```json
{
  "success": true,
  "message": "PDF успешно обработан. Найдено 45 занятий.",
  "statistics": {
    "total": 45,
    "by_day": {
      "Montag": 10,
      "Dienstag": 9,
      "Mittwoch": 8,
      "Donnerstag": 10,
      "Freitag": 8
    },
    "days": ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag"]
  },
  "items": [
    {
      "Wochentag": "Montag",
      "VeranstaltungCode": "INF101",
      "Veranstaltung": "Введение в программирование",
      "Zyklus": "wöch.",
      "Anfang": "09:00",
      "Ende": "10:30",
      "Raum": "A-204",
      "Dozent": "Prof. Schmidt"
    }
  ]
}
```

## Документация API

После запуска сервера документация доступна по адресам:

- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`
- **OpenAPI JSON:** `http://localhost:8000/openapi.json`

## Использование

### cURL

```bash
curl -X POST "http://localhost:8000/upload" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@schedule.pdf"
```

### Python (requests)

```python
import requests

url = "http://localhost:8000/upload"
files = {"file": open("schedule.pdf", "rb")}

response = requests.post(url, files=files)
data = response.json()

print(f"Найдено занятий: {data['statistics']['total']}")
for item in data['items']:
    print(f"{item['Wochentag']}: {item['Veranstaltung']}")
```

### JavaScript (fetch)

```javascript
const formData = new FormData();
formData.append('file', fileInput.files[0]);

fetch('http://localhost:8000/upload', {
  method: 'POST',
  body: formData
})
  .then(response => response.json())
  .then(data => {
    console.log('Успешно обработано:', data.statistics.total, 'занятий');
    console.log('Данные:', data.items);
  });
```

## Ограничения

- Максимальный размер файла: 10 MB
- Поддерживаемый формат: PDF
- Кодировка: UTF-8

## CLI скрипт (устаревший метод)

Также доступен оригинальный CLI скрипт:

```bash
python3 convert_schedule.py
```

## Входной формат

Скрипт обрабатывает PDF файлы с расписанием, которые содержат таблицы со следующими колонками:
- Zyklus (цикл)
- Anfang (начало)
- Ende (конец)
- Veranstaltung (название курса)
- Raum (комната)
- Dozent (преподаватель)

## Выходной формат

JSON файл со следующей структурой:

```json
{
  "items": [
    {
      "Wochentag": "Montag",
      "VeranstaltungCode": "SPR06560",
      "Veranstaltung": "Techn. Englisch f. Informatiker Gr1 (IF)",
      "Zyklus": "wöch.",
      "Anfang": "11:20",
      "Ende": "12:50",
      "Raum": "PKB165a",
      "Dozent": ""
    }
  ]
}
```

### Поля

- **Wochentag**: День недели (Montag, Dienstag, Mittwoch, Donnerstag, Freitag)
- **VeranstaltungCode**: Код курса (например, "PTI06770", "SPR06560")
- **Veranstaltung**: Название курса
- **Zyklus**: Периодичность занятия (wöch. = еженедельно, Z 1, Z 2, KW 41,42 и т.д.)
- **Anfang**: Время начала (формат HH:MM)
- **Ende**: Время окончания (формат HH:MM)
- **Raum**: Комната (например, "PKB165a", "GAB344")
- **Dozent**: Преподаватель

## Особенности

- Автоматически извлекает код курса из названия курса
- Обрабатывает многострочные ячейки в PDF
- Поддерживает таблицы, разделённые по дням недели
- Обрабатывает продолжение таблиц на следующих страницах
- Заполняет пустые поля цикла значением "wöch." по умолчанию

## Результаты обработки

При успешной обработке файла `Lehrveranstaltungsplan_2025.pdf` получено:

- **Всего занятий**: 17
- **Montag**: 4 занятий
- **Dienstag**: 3 занятий
- **Mittwoch**: 6 занятий
- **Donnerstag**: 2 занятий
- **Freitag**: 2 занятий

## Структура проекта

```
.
├── main.py                 # FastAPI приложение
├── schedule_parser.py      # Сервис парсинга PDF
├── convert_schedule.py     # Оригинальный CLI скрипт
├── requirements.txt        # Зависимости
└── README.md              # Документация
```

## Обработка ошибок

API возвращает следующие HTTP коды:

- `200` - Успешная обработка
- `400` - Неверный формат файла или данных
- `413` - Файл слишком большой
- `500` - Внутренняя ошибка сервера

Все ошибки возвращаются в формате:

```json
{
  "success": false,
  "error": "Описание ошибки",
  "details": "Детальная информация"
}
```

## Логирование

Логи выводятся в консоль с уровнем INFO и выше. Формат:

```
2025-01-15 10:30:45 - main - INFO - Получен файл: schedule.pdf
2025-01-15 10:30:46 - schedule_parser - INFO - Обработка страницы 1...
2025-01-15 10:30:47 - main - INFO - Успешно обработано 45 занятий
```

## Автор

Создано для автоматизации обработки расписания занятий Westsächsische Hochschule Zwickau.
