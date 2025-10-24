# Архитектура приложения

## 🏗️ Общая структура

```
┌─────────────────────────────────────────────────────────────────┐
│                         Пользователь                            │
└────────────┬────────────────────────────────────┬───────────────┘
             │                                    │
             │ HTTP                               │ HTTP
             │ POST /upload                       │ GET /
             │                                    │
┌────────────▼────────────────────────────────────▼───────────────┐
│                         FastAPI App                             │
│                         (main.py)                               │
│                                                                 │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐         │
│  │   /upload    │  │   /health    │  │      /       │         │
│  │   endpoint   │  │   endpoint   │  │   endpoint   │         │
│  └──────┬───────┘  └──────────────┘  └──────────────┘         │
│         │                                                       │
│         │ 1. Валидация файла                                   │
│         │ 2. Сохранение во временный файл                      │
│         │ 3. Вызов парсера                                     │
│         │ 4. Формирование ответа                               │
│         │                                                       │
└─────────┼───────────────────────────────────────────────────────┘
          │
          │ pdf_source
          │
┌─────────▼───────────────────────────────────────────────────────┐
│                  ScheduleParserService                          │
│                  (schedule_parser.py)                           │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  parse_pdf()                                             │  │
│  │    ├─► Открывает PDF (pdfplumber)                       │  │
│  │    ├─► Извлекает таблицы                                │  │
│  │    ├─► Находит секции дней (_find_day_sections)         │  │
│  │    ├─► Определяет колонки (_extract_column_indices)     │  │
│  │    ├─► Парсит строки (_parse_table_with_headers)        │  │
│  │    │    └─► Обрабатывает каждую строку                  │  │
│  │    │         (_parse_table_row)                          │  │
│  │    │          ├─► Очищает текст (clean_text)            │  │
│  │    │          ├─► Валидирует данные                     │  │
│  │    │          ├─► Извлекает код (extract_course_code)   │  │
│  │    │          └─► Создает ScheduleItem                  │  │
│  │    └─► Возвращает List[ScheduleItem]                    │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  get_statistics()                                        │  │
│  │    └─► Вычисляет статистику по занятиям                 │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                 │
└─────────┬───────────────────────────────────────────────────────┘
          │
          │ List[ScheduleItem]
          │
┌─────────▼───────────────────────────────────────────────────────┐
│                      ScheduleItem                               │
│                      (dataclass)                                │
│                                                                 │
│  ┌────────────────────────────────────────────────────────┐    │
│  │  Wochentag: str          # День недели                 │    │
│  │  VeranstaltungCode: str  # Код курса (INF101)          │    │
│  │  Veranstaltung: str      # Название курса              │    │
│  │  Zyklus: str             # Периодичность (wöch.)       │    │
│  │  Anfang: str             # Время начала (09:00)        │    │
│  │  Ende: str               # Время окончания (10:30)     │    │
│  │  Raum: str               # Комната (A-204)             │    │
│  │  Dozent: str             # Преподаватель (Schmidt)     │    │
│  └────────────────────────────────────────────────────────┘    │
│                                                                 │
│  to_dict() → dict  # Конвертация в словарь для JSON            │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🔄 Поток данных

### 1. Загрузка файла через API

```
Клиент                    FastAPI                   Parser
  │                          │                         │
  │─────POST /upload────────►│                         │
  │  (multipart/form-data)   │                         │
  │                          │                         │
  │                          │──Валидация──►           │
  │                          │  ✓ Тип файла            │
  │                          │  ✓ Размер               │
  │                          │  ✓ Расширение           │
  │                          │                         │
  │                          │──Сохранение──►          │
  │                          │  /tmp/xxx.pdf           │
  │                          │                         │
  │                          │─────parse_pdf()────────►│
  │                          │                         │
  │                          │                         │──Обработка PDF
  │                          │                         │  ├─ Извлечение таблиц
  │                          │                         │  ├─ Поиск секций
  │                          │                         │  ├─ Определение колонок
  │                          │                         │  └─ Парсинг строк
  │                          │                         │
  │                          │◄──List[ScheduleItem]────│
  │                          │                         │
  │                          │──get_statistics()──────►│
  │                          │◄────Statistics──────────│
  │                          │                         │
  │                          │──Очистка temp file──►   │
  │                          │                         │
  │◄────JSON Response────────│                         │
  │  {success, stats, items} │                         │
  │                          │                         │
```

---

## 📦 Компоненты

### main.py - FastAPI Application

**Ответственность:**
- HTTP endpoints
- Валидация входных данных
- Управление временными файлами
- CORS middleware
- Обработка ошибок
- Логирование

**Основные функции:**

```python
@app.post("/upload")
async def upload_schedule_pdf(file: UploadFile):
    """
    1. Валидирует файл (тип, размер, расширение)
    2. Сохраняет во временный файл
    3. Вызывает парсер
    4. Возвращает JSON с результатами
    5. Очищает временные файлы
    """

@app.get("/health")
async def health_check():
    """Проверка здоровья сервиса"""

@app.get("/")
async def root():
    """Возвращает HTML интерфейс"""
```

**Модели данных (Pydantic):**
```python
class ScheduleItemResponse(BaseModel):
    Wochentag: str
    VeranstaltungCode: str
    Veranstaltung: str
    Zyklus: str
    Anfang: str
    Ende: str
    Raum: str
    Dozent: str

class StatisticsResponse(BaseModel):
    total: int
    by_day: dict
    days: List[str]

class ScheduleResponse(BaseModel):
    success: bool
    message: str
    statistics: StatisticsResponse
    items: List[ScheduleItemResponse]
```

---

### schedule_parser.py - Parser Service

**Ответственность:**
- Извлечение таблиц из PDF
- Поиск структуры расписания
- Парсинг данных занятий
- Создание объектов данных
- Валидация извлеченных данных

**Основные компоненты:**

```python
@dataclass
class ScheduleItem:
    """Модель данных занятия"""
    # Поля занятия...

    def to_dict(self) -> dict:
        """Конвертация в словарь"""

class ScheduleParserService:
    """Сервис парсинга"""

    # Константы
    DAYS_OF_WEEK = ['Montag', 'Dienstag', ...]
    REQUIRED_COLUMNS = ['anfang', 'ende', ...]

    # Состояние
    last_day: str
    last_col_indices: dict

    # Публичные методы
    def parse_pdf(pdf_source) -> List[ScheduleItem]:
        """Основной метод парсинга"""

    def get_statistics(items) -> dict:
        """Вычисление статистики"""

    # Приватные методы
    def _find_day_sections(table) -> List[tuple]:
        """Поиск секций дней недели"""

    def _extract_column_indices(header) -> dict:
        """Определение индексов колонок"""

    def _parse_table_with_headers(...) -> List[ScheduleItem]:
        """Парсинг таблицы с заголовками"""

    def _parse_table_row(...) -> Optional[ScheduleItem]:
        """Парсинг одной строки"""

    @staticmethod
    def extract_course_code(text) -> Tuple[str, str]:
        """Извлечение кода курса"""

    @staticmethod
    def clean_text(text) -> str:
        """Очистка текста"""
```

---

## 🎨 Дизайн-паттерны

### 1. Service Pattern
```python
# Бизнес-логика отделена в сервис
parser = ScheduleParserService()
items = parser.parse_pdf(file)
```

### 2. Dependency Injection
```python
# FastAPI автоматически инжектит зависимости
async def upload(file: UploadFile = File(...)):
    pass
```

### 3. Data Transfer Object (DTO)
```python
# Pydantic модели для валидации и сериализации
class ScheduleResponse(BaseModel):
    success: bool
    items: List[ScheduleItemResponse]
```

### 4. Facade Pattern
```python
# Простой интерфейс для сложной логики
parser.parse_pdf(source)  # Скрывает всю сложность парсинга
```

### 5. State Pattern
```python
# Парсер сохраняет состояние для обработки продолжений
self.last_day = day
self.last_col_indices = col_indices
```

---

## 🔐 Безопасность

### Валидация входных данных

```python
# 1. Тип файла
if file.content_type not in ['application/pdf']:
    raise HTTPException(400, "Неверный тип файла")

# 2. Расширение
if not file.filename.endswith('.pdf'):
    raise HTTPException(400, "Неверное расширение")

# 3. Размер
if file_size > MAX_FILE_SIZE:
    raise HTTPException(413, "Файл слишком большой")

# 4. Пустой файл
if file_size == 0:
    raise HTTPException(400, "Пустой файл")
```

### Очистка ресурсов

```python
try:
    # Обработка файла
    pass
finally:
    # Гарантированная очистка временного файла
    if tmp_file_path.exists():
        tmp_file_path.unlink()
```

### CORS

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # В продакшене - конкретные домены
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

---

## 🚀 Масштабируемость

### Текущая архитектура

```
┌─────────────┐
│   Client    │
└──────┬──────┘
       │
┌──────▼──────┐
│  FastAPI    │  ← Один процесс
│   Uvicorn   │
└─────────────┘
```

### Продакшн (с workers)

```
┌─────────────┐
│   Client    │
└──────┬──────┘
       │
┌──────▼──────────────────────┐
│        Nginx/Load Balancer  │
└──────┬──────────────────────┘
       │
       ├─────────┬─────────┬─────────┐
       │         │         │         │
┌──────▼───┐ ┌──▼───┐ ┌──▼───┐ ┌──▼───┐
│ Worker 1 │ │ W 2  │ │ W 3  │ │ W 4  │  ← Несколько workers
└──────────┘ └──────┘ └──────┘ └──────┘
```

**Запуск с workers:**
```bash
uvicorn main:app --workers 4 --host 0.0.0.0 --port 8000
```

---

## 📊 Производительность

### Временная сложность

| Операция | Сложность | Примечание |
|----------|-----------|------------|
| Открытие PDF | O(n) | n = размер файла |
| Извлечение таблиц | O(m) | m = количество таблиц |
| Поиск секций | O(r) | r = количество строк |
| Парсинг строки | O(1) | Константное время |
| **Итого** | **O(n + m×r)** | Линейная сложность |

### Оптимизации

1. **Потоковая обработка** - файл не загружается целиком в память
2. **Ранний выход** - пропуск невалидных строк сразу
3. **Кеширование индексов** - сохранение `col_indices` для продолжений
4. **Временные файлы** - не держим PDF в памяти

---

## 🧪 Тестирование

### Юнит-тесты (TODO)

```python
def test_extract_course_code():
    code, name = extract_course_code("INF101 Programming")
    assert code == "INF101"
    assert name == "Programming"

def test_clean_text():
    result = clean_text("  Hello   World  \n")
    assert result == "Hello World"

def test_parse_empty_pdf():
    parser = ScheduleParserService()
    items = parser.parse_pdf("empty.pdf")
    assert len(items) == 0
```

### Интеграционные тесты (TODO)

```python
def test_upload_valid_pdf():
    response = client.post("/upload", files={"file": pdf_file})
    assert response.status_code == 200
    assert "success" in response.json()

def test_upload_invalid_file():
    response = client.post("/upload", files={"file": txt_file})
    assert response.status_code == 400
```

---

## 📝 Логирование

### Уровни логов

```python
logger.info("Обработка страницы 1...")        # Информация
logger.warning("Пропуск секции: нет колонок")  # Предупреждение
logger.error("Ошибка при парсинге PDF")        # Ошибка
```

### Структура логов

```
2025-01-15 10:30:45 - main - INFO - Получен файл: schedule.pdf
2025-01-15 10:30:46 - schedule_parser - INFO - Обработка страницы 1...
2025-01-15 10:30:46 - schedule_parser - INFO - Секция Montag: найдено 10 занятий
2025-01-15 10:30:47 - main - INFO - Успешно обработано 45 занятий
```

---

## 🐳 Контейнеризация

### Docker архитектура

```
┌──────────────────────────────────┐
│     Docker Container             │
│                                  │
│  ┌────────────────────────────┐  │
│  │   Python 3.11-slim         │  │
│  │   ├─ FastAPI               │  │
│  │   ├─ Uvicorn               │  │
│  │   ├─ pdfplumber            │  │
│  │   └─ Dependencies          │  │
│  └────────────────────────────┘  │
│                                  │
│  Порт: 8000                      │
│  User: appuser (непривилегир.)   │
│  Healthcheck: /health            │
└──────────────────────────────────┘
```

---

## 🎯 Итого

Архитектура построена на принципах:

✅ **Separation of Concerns** - разделение ответственности
✅ **Single Responsibility** - каждый модуль делает одно дело
✅ **Dependency Injection** - гибкая работа с зависимостями
✅ **Error Handling** - обработка всех возможных ошибок
✅ **Testability** - легко тестируемый код
✅ **Scalability** - можно масштабировать с workers
✅ **Security** - валидация и защита данных
