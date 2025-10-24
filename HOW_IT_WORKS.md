# Как работает парсер расписания

## 📋 Оглавление

1. [Общий процесс](#общий-процесс)
2. [Структура PDF](#структура-pdf)
3. [Этапы парсинга](#этапы-парсинга)
4. [Ключевые функции](#ключевые-функции)
5. [Обработка сложных случаев](#обработка-сложных-случаев)
6. [Примеры](#примеры)

---

## 🔄 Общий процесс

```
┌──────────────┐
│  PDF файл    │
└──────┬───────┘
       │
       ▼
┌──────────────────────────┐
│  pdfplumber.open()       │  ← Открываем PDF
└──────┬───────────────────┘
       │
       ▼
┌──────────────────────────┐
│  page.extract_tables()   │  ← Извлекаем таблицы
└──────┬───────────────────┘
       │
       ▼
┌──────────────────────────┐
│  Находим дни недели      │  ← Montag, Dienstag...
└──────┬───────────────────┘
       │
       ▼
┌──────────────────────────┐
│  Определяем колонки      │  ← Zyklus, Anfang, Ende...
└──────┬───────────────────┘
       │
       ▼
┌──────────────────────────┐
│  Парсим строки           │  ← Извлекаем данные
└──────┬───────────────────┘
       │
       ▼
┌──────────────────────────┐
│  ScheduleItem            │  ← Объект с данными
└──────┬───────────────────┘
       │
       ▼
┌──────────────────────────┐
│  JSON результат          │
└──────────────────────────┘
```

---

## 📄 Структура PDF

Ваш PDF файл имеет следующую структуру:

```
╔═══════════════════════════════════════════════════════════════════╗
║                         Страница 1                                ║
╠═══════════════════════════════════════════════════════════════════╣
║                                                                   ║
║  Montag                          ← День недели (заголовок секции)║
║  ┌────────┬────────┬───────┬──────────────┬────────┬──────────┐  ║
║  │ Zyklus │ Anfang │ Ende  │Veranstaltung │ Raum   │ Dozent   │  ║ ← Заголовок таблицы
║  ├────────┼────────┼───────┼──────────────┼────────┼──────────┤  ║
║  │ wöch.  │ 09:00  │ 10:30 │ INF101 Prog. │ A-204  │ Schmidt  │  ║ ← Данные занятия
║  │ wöch.  │ 11:00  │ 12:30 │ MAT201 Math  │ B-105  │ Mueller  │  ║
║  └────────┴────────┴───────┴──────────────┴────────┴──────────┘  ║
║                                                                   ║
║  Dienstag                        ← Следующий день                ║
║  ┌────────┬────────┬───────┬──────────────┬────────┬──────────┐  ║
║  │ Zyklus │ Anfang │ Ende  │Veranstaltung │ Raum   │ Dozent   │  ║
║  ├────────┼────────┼───────┼──────────────┼────────┼──────────┤  ║
║  │ wöch.  │ 08:00  │ 09:30 │ PHY301 Phys. │ C-301  │ Weber    │  ║
║  └────────┴────────┴───────┴──────────────┴────────┴──────────┘  ║
║                                                                   ║
╚═══════════════════════════════════════════════════════════════════╝

╔═══════════════════════════════════════════════════════════════════╗
║                         Страница 2                                ║
╠═══════════════════════════════════════════════════════════════════╣
║  (Продолжение Dienstag без заголовка)                            ║
║  │ wöch.  │ 10:00  │ 11:30 │ CHE401 Chem. │ D-201  │ Fischer  │  ║
║  │ wöch.  │ 13:00  │ 14:30 │ BIO501 Bio.  │ E-102  │ Becker   │  ║
║                                                                   ║
║  Mittwoch                        ← Новый день                    ║
║  ┌────────┬────────┬───────┬──────────────┬────────┬──────────┐  ║
║  ...                                                              ║
╚═══════════════════════════════════════════════════════════════════╝
```

---

## 🔧 Этапы парсинга

### Этап 1: Открытие PDF

```python
with pdfplumber.open(pdf_source) as pdf:
    for page_num, page in enumerate(pdf.pages):
        tables = page.extract_tables()
```

**Что происходит:**
- `pdfplumber` открывает PDF и читает его структуру
- Для каждой страницы извлекаем таблицы
- Таблица представлена как список списков: `[[row1_col1, row1_col2], [row2_col1, row2_col2]]`

**Пример результата:**
```python
table = [
    ['Montag', '', '', '', '', ''],
    ['Zyklus', 'Anfang', 'Ende', 'Veranstaltung', 'Raum', 'Dozent'],
    ['wöch.', '09:00', '10:30', 'INF101 Programming', 'A-204', 'Schmidt'],
    ['wöch.', '11:00', '12:30', 'MAT201 Mathematics', 'B-105', 'Mueller']
]
```

---

### Этап 2: Поиск секций дней недели

```python
sections = self._find_day_sections(table)
# Возвращает: [(day, header_idx, start_idx, end_idx), ...]
```

**Функция `_find_day_sections()` ищет:**

1. **Строку с днем недели** (Montag, Dienstag и т.д.)
2. **Следующую строку с заголовком** (содержит "Zyklus")
3. **Начало данных** (строка после заголовка)
4. **Конец секции** (до следующего дня или конца таблицы)

**Алгоритм:**
```python
def _find_day_sections(self, table):
    sections = []
    i = 0

    while i < len(table):
        row = table[i]

        # Проверяем, это день недели?
        if row[0] in ['Montag', 'Dienstag', 'Mittwoch', 'Donnerstag', 'Freitag']:
            day = row[0]

            # Следующая строка - заголовок?
            if i + 1 < len(table) and 'Zyklus' in table[i + 1][0]:
                header_idx = i + 1
                start_idx = i + 2  # Данные начинаются здесь

                # Ищем конец секции
                end_idx = len(table)
                for j in range(i + 2, len(table)):
                    if table[j][0] in DAYS_OF_WEEK:
                        end_idx = j
                        break

                sections.append((day, header_idx, start_idx, end_idx))
                i = end_idx
                continue

        i += 1

    return sections
```

**Результат:**
```python
sections = [
    ('Montag', 1, 2, 10),      # Montag: строки 2-10
    ('Dienstag', 11, 12, 20),  # Dienstag: строки 12-20
    ('Mittwoch', 21, 22, 30)   # Mittwoch: строки 22-30
]
```

---

### Этап 3: Определение индексов колонок

```python
col_indices = self._extract_column_indices(header)
```

**Почему это нужно?**
- Колонки могут быть в разном порядке
- Некоторых колонок может не быть
- Нужно гибко находить нужные поля

**Алгоритм:**
```python
def _extract_column_indices(self, header):
    col_indices = {}

    for i, cell in enumerate(header):
        if cell:
            cell_lower = cell.lower().strip()

            if 'zyklus' in cell_lower:
                col_indices['zyklus'] = i
            elif 'anfang' in cell_lower:
                col_indices['anfang'] = i
            elif 'ende' in cell_lower:
                col_indices['ende'] = i
            elif 'veranstaltung' in cell_lower:
                col_indices['veranstaltung'] = i
            elif 'raum' in cell_lower:
                col_indices['raum'] = i
            elif 'dozent' in cell_lower:
                col_indices['dozent'] = i

    return col_indices
```

**Пример:**
```python
header = ['Zyklus', 'Anfang', 'Ende', 'Veranstaltung', 'Raum', 'Dozent']

col_indices = {
    'zyklus': 0,
    'anfang': 1,
    'ende': 2,
    'veranstaltung': 3,
    'raum': 4,
    'dozent': 5
}
```

---

### Этап 4: Парсинг строк

```python
items = self._parse_table_with_headers(table, start_idx, end_idx, day, col_indices)
```

**Для каждой строки:**

1. **Извлекаем данные** по индексам колонок
2. **Очищаем текст** (удаляем лишние пробелы)
3. **Валидируем** (проверяем наличие обязательных полей)
4. **Извлекаем код курса** из названия
5. **Создаем объект** `ScheduleItem`

**Код:**
```python
def _parse_table_row(self, row, current_day, col_indices):
    # Извлекаем данные по индексам
    zyklus = clean_text(row[col_indices.get('zyklus', 0)])
    anfang = clean_text(row[col_indices.get('anfang', 1)])
    ende = clean_text(row[col_indices.get('ende', 2)])
    veranstaltung = clean_text(row[col_indices.get('veranstaltung', 3)])
    raum = clean_text(row[col_indices.get('raum', 4)])
    dozent = clean_text(row[col_indices.get('dozent', 5)])

    # Валидация
    if not anfang or not ende or not veranstaltung:
        return None

    if not re.match(r'\d{1,2}:\d{2}', anfang):
        return None

    # Извлечение кода курса
    # "INF101 Programming" → code="INF101", name="Programming"
    code, name = extract_course_code(veranstaltung)

    # Создаем объект
    return ScheduleItem(
        Wochentag=current_day,
        VeranstaltungCode=code,
        Veranstaltung=name,
        Zyklus=zyklus or "wöch.",
        Anfang=anfang,
        Ende=ende,
        Raum=raum,
        Dozent=dozent
    )
```

---

### Этап 5: Извлечение кода курса

```python
code, name = extract_course_code("INF101 Introduction to Programming")
# code = "INF101"
# name = "Introduction to Programming"
```

**Алгоритм:**
```python
def extract_course_code(veranstaltung: str) -> Tuple[str, str]:
    # Ищем паттерн: буквы + цифры в начале строки
    match = re.match(r'^([A-Z]+\d+)\s+(.+)$', veranstaltung.strip())

    if match:
        return match.group(1), match.group(2).strip()

    # Если нет кода, возвращаем пустой код и всю строку как название
    return "", veranstaltung.strip()
```

**Примеры:**
```python
"INF101 Programming"           → ("INF101", "Programming")
"MAT201 Mathematics Advanced"  → ("MAT201", "Mathematics Advanced")
"Physical Education"           → ("", "Physical Education")
```

---

## 🎯 Обработка сложных случаев

### Случай 1: Продолжение таблицы на следующей странице

**Проблема:**
```
Страница 1:
  Dienstag
  ┌───────────────┐
  │ занятие 1     │
  │ занятие 2     │
  └───────────────┘

Страница 2:
  (нет заголовка "Dienstag")
  │ занятие 3     │  ← Продолжение!
  │ занятие 4     │
```

**Решение:**
```python
# Сохраняем последний обработанный день и индексы колонок
self.last_day = day
self.last_col_indices = col_indices

# При обработке следующей таблицы:
if not sections and self.last_day and self.last_col_indices:
    # Это продолжение предыдущего дня!
    items = parse_table_with_headers(
        table, 0, len(table),
        self.last_day,           # Используем сохраненный день
        self.last_col_indices    # Используем сохраненные индексы
    )
```

---

### Случай 2: Пустые или некорректные строки

**Фильтрация:**
```python
# Пропускаем строки без времени
if not anfang or not ende:
    continue

# Пропускаем строки с неправильным форматом времени
if not re.match(r'\d{1,2}:\d{2}', anfang):
    continue

# Пропускаем строки без названия курса
if not veranstaltung:
    continue
```

---

### Случай 3: Пустой цикл

**Проблема:** Иногда поле "Zyklus" пустое

**Решение:**
```python
if not zyklus:
    zyklus = "wöch."  # Используем по умолчанию
```

---

## 📊 Примеры работы

### Пример 1: Простая таблица

**Вход (PDF таблица):**
```
Montag
┌────────┬────────┬───────┬──────────────┬────────┬──────────┐
│ Zyklus │ Anfang │ Ende  │Veranstaltung │ Raum   │ Dozent   │
├────────┼────────┼───────┼──────────────┼────────┼──────────┤
│ wöch.  │ 09:00  │ 10:30 │ INF101 Prog. │ A-204  │ Schmidt  │
└────────┴────────┴───────┴──────────────┴────────┴──────────┘
```

**Этапы обработки:**

1. **Извлечение таблицы:**
   ```python
   table = [
       ['Montag', '', '', '', '', ''],
       ['Zyklus', 'Anfang', 'Ende', 'Veranstaltung', 'Raum', 'Dozent'],
       ['wöch.', '09:00', '10:30', 'INF101 Prog.', 'A-204', 'Schmidt']
   ]
   ```

2. **Поиск секции:**
   ```python
   sections = [('Montag', 1, 2, 3)]
   ```

3. **Индексы колонок:**
   ```python
   col_indices = {
       'zyklus': 0, 'anfang': 1, 'ende': 2,
       'veranstaltung': 3, 'raum': 4, 'dozent': 5
   }
   ```

4. **Парсинг строки:**
   ```python
   row = ['wöch.', '09:00', '10:30', 'INF101 Prog.', 'A-204', 'Schmidt']

   # Извлечение
   zyklus = 'wöch.'
   anfang = '09:00'
   ende = '10:30'
   veranstaltung = 'INF101 Prog.'
   raum = 'A-204'
   dozent = 'Schmidt'

   # Извлечение кода
   code = 'INF101'
   name = 'Prog.'
   ```

5. **Результат:**
   ```json
   {
     "Wochentag": "Montag",
     "VeranstaltungCode": "INF101",
     "Veranstaltung": "Prog.",
     "Zyklus": "wöch.",
     "Anfang": "09:00",
     "Ende": "10:30",
     "Raum": "A-204",
     "Dozent": "Schmidt"
   }
   ```

---

### Пример 2: Продолжение на следующей странице

**Страница 1:**
```python
table1 = [
    ['Dienstag', '', '', '', '', ''],
    ['Zyklus', 'Anfang', 'Ende', 'Veranstaltung', 'Raum', 'Dozent'],
    ['wöch.', '08:00', '09:30', 'MAT201 Math', 'B-105', 'Mueller']
]
# Сохраняем: last_day = 'Dienstag', last_col_indices = {...}
```

**Страница 2:**
```python
table2 = [
    ['wöch.', '10:00', '11:30', 'PHY301 Physics', 'C-301', 'Weber']
]

# Нет секций (нет заголовка "Dienstag")
# → Используем last_day='Dienstag' и last_col_indices
```

**Результат:** Оба занятия отнесены к Dienstag

---

## 🔑 Ключевые концепции

### 1. **Секции (Sections)**
- Каждый день недели = отдельная секция
- Секция = (день, индекс_заголовка, начало_данных, конец_данных)

### 2. **Индексы колонок (Column Indices)**
- Гибкая навигация по таблице
- Не зависит от порядка колонок
- Позволяет обрабатывать разные форматы

### 3. **Состояние парсера (Parser State)**
- `last_day` - последний обработанный день
- `last_col_indices` - индексы колонок последней таблицы
- Позволяет обрабатывать продолжения на следующих страницах

### 4. **Валидация**
- Проверка формата времени (HH:MM)
- Проверка наличия обязательных полей
- Фильтрация некорректных строк

---

## 🎓 Итого

Парсер работает следующим образом:

1. ✅ Открывает PDF с помощью `pdfplumber`
2. ✅ Извлекает таблицы как двумерные массивы
3. ✅ Находит секции дней недели
4. ✅ Определяет индексы колонок из заголовков
5. ✅ Парсит каждую строку с валидацией
6. ✅ Извлекает код курса регулярным выражением
7. ✅ Создает объекты `ScheduleItem`
8. ✅ Обрабатывает продолжения на следующих страницах
9. ✅ Возвращает список всех занятий

Результат: структурированный JSON со всеми занятиями! 🎉
