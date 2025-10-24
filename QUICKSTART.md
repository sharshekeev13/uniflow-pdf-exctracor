# Быстрый старт

## 1. Установка

```bash
# Создайте виртуальное окружение
python3 -m venv venv

# Активируйте его
source venv/bin/activate  # Mac/Linux
# или
venv\Scripts\activate  # Windows

# Установите зависимости
pip install -r requirements.txt
```

## 2. Запуск сервера

```bash
python main.py
```

Сервер запустится на `http://localhost:8000`

## 3. Использование

### Веб-интерфейс
Откройте браузер: `http://localhost:8000`

### API документация
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### Тестовый клиент (Python)

```bash
python test_client.py path/to/your/schedule.pdf
```

### cURL

```bash
curl -X POST "http://localhost:8000/upload" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@schedule.pdf"
```

## Структура ответа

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
  "items": [...]
}
```

## Требования

- Python 3.8+
- PDF файл с расписанием (макс. 10 MB)

## Поддержка

Если возникли проблемы:
1. Убедитесь, что сервер запущен
2. Проверьте формат PDF файла
3. Проверьте логи в консоли
