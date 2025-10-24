#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Финальный рабочий скрипт для конвертации расписания занятий из PDF в JSON
Обрабатывает все дни недели, включая продолжение на второй странице
"""

import pdfplumber
import json
import re
from typing import List, Dict, Optional


def extract_course_code(veranstaltung: str) -> tuple:
    """
    Извлекает код курса из названия курса
    """
    if not veranstaltung:
        return "", ""
    
    veranstaltung = ' '.join(veranstaltung.split())
    
    match = re.match(r'^([A-Z]+\d+)\s+(.+)$', veranstaltung.strip())
    if match:
        return match.group(1), match.group(2).strip()
    return "", veranstaltung.strip()


def clean_text(text: Optional[str]) -> str:
    """
    Очищает текст от лишних пробелов и переносов строк
    """
    if text is None:
        return ""
    return ' '.join(text.split())


def parse_table_with_headers(table, start_row, end_row, current_day, col_indices):
    """
    Парсит таблицу с известными индексами колонок
    """
    items = []
    
    for row_idx in range(start_row, end_row):
        if row_idx >= len(table):
            break
            
        row = table[row_idx]
        
        if not row or len(row) <= max(col_indices.values()):
            continue
        
        zyklus = clean_text(row[col_indices.get('zyklus', 0)])
        anfang = clean_text(row[col_indices.get('anfang', 1)])
        ende = clean_text(row[col_indices.get('ende', 2)])
        veranstaltung = clean_text(row[col_indices.get('veranstaltung', 3)])
        raum = clean_text(row[col_indices.get('raum', 4)])
        dozent = clean_text(row[col_indices.get('dozent', 5)]) if 'dozent' in col_indices else ""
        
        # Пропускаем строки без времени
        if not anfang or not ende:
            continue
        
        # Проверяем формат времени
        if not re.match(r'\d{1,2}:\d{2}', anfang):
            continue
        
        # Пропускаем строки без названия курса
        if not veranstaltung:
            continue
        
        # Если цикл пустой, используем "wöch." по умолчанию
        if not zyklus:
            zyklus = "wöch."
        
        code, veranstaltung_name = extract_course_code(veranstaltung)
        
        item = {
            "Wochentag": current_day,
            "VeranstaltungCode": code,
            "Veranstaltung": veranstaltung_name,
            "Zyklus": zyklus,
            "Anfang": anfang,
            "Ende": ende,
            "Raum": raum,
            "Dozent": dozent
        }
        
        items.append(item)
    
    return items


def parse_schedule_pdf(pdf_path: str) -> List[Dict]:
    """
    Парсит PDF файл с расписанием
    """
    all_items = []
    days_of_week = ['Montag', 'Dienstag', 'Mittwoch', 'Donnerstag', 'Freitag']
    last_day = ""
    last_col_indices = {}
    
    with pdfplumber.open(pdf_path) as pdf:
        for page_num, page in enumerate(pdf.pages):
            print(f"Обработка страницы {page_num + 1}...")
            
            tables = page.extract_tables()
            
            for t_idx, table in enumerate(tables):
                if not table or len(table) < 1:
                    continue
                
                # Ищем все дни недели и заголовки в таблице
                sections = []  # [(day, header_idx, start_idx, end_idx), ...]
                
                i = 0
                while i < len(table):
                    row = table[i]
                    
                    # Проверяем, является ли это день недели
                    if row and row[0] and row[0].strip() in days_of_week:
                        day = row[0].strip()
                        
                        # Следующая строка должна быть заголовком
                        if i + 1 < len(table):
                            next_row = table[i + 1]
                            if next_row and next_row[0] and 'Zyklus' in next_row[0]:
                                header_idx = i + 1
                                start_idx = i + 2
                                
                                # Найдем конец секции
                                end_idx = len(table)
                                for j in range(i + 2, len(table)):
                                    if table[j] and table[j][0] and table[j][0].strip() in days_of_week:
                                        end_idx = j
                                        break
                                
                                sections.append((day, header_idx, start_idx, end_idx))
                                i = end_idx
                                continue
                    
                    i += 1
                
                # Если нет секций (нет заголовков), это может быть продолжение с предыдущей страницы
                if not sections and last_day and last_col_indices:
                    print(f"  Таблица {t_idx + 1}: продолжение {last_day}")
                    items = parse_table_with_headers(table, 0, len(table), last_day, last_col_indices)
                    all_items.extend(items)
                    print(f"    - Добавлено {len(items)} занятий")
                    continue
                
                # Обрабатываем каждую секцию с заголовками
                for day, header_idx, start_idx, end_idx in sections:
                    header = table[header_idx]
                    
                    # Определяем индексы колонок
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
                    
                    required_cols = ['anfang', 'ende', 'veranstaltung', 'raum']
                    if not all(col in col_indices for col in required_cols):
                        continue
                    
                    # Сохраняем для возможного продолжения на следующей странице
                    last_day = day
                    last_col_indices = col_indices
                    
                    items = parse_table_with_headers(table, start_idx, end_idx, day, col_indices)
                    all_items.extend(items)
                    print(f"  Секция {day}: найдено {len(items)} занятий")
    
    return all_items


def main():
    """
    Основная функция
    """
    pdf_path = '/mnt/user-data/uploads/Lehrveranstaltungsplan_2025.pdf'
    output_path = '/mnt/user-data/outputs/schedule.json'
    
    print("="*70)
    print("  Конвертер расписания PDF → JSON")
    print("="*70)
    print()
    
    items = parse_schedule_pdf(pdf_path)
    
    result = {
        "items": items
    }
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    
    print()
    print("="*70)
    print(f"  ✓ Обработка завершена успешно!")
    print(f"  ✓ Всего найдено занятий: {len(items)}")
    print(f"  ✓ Результат сохранен в: schedule.json")
    print("="*70)
    print()
    
    if items:
        days_count = {}
        for item in items:
            day = item['Wochentag']
            days_count[day] = days_count.get(day, 0) + 1
        
        print("📅 Распределение занятий по дням недели:")
        print()
        for day in ['Montag', 'Dienstag', 'Mittwoch', 'Donnerstag', 'Freitag']:
            if day in days_count:
                print(f"  {day:12s}: {days_count[day]:2d} занятий")
            else:
                print(f"  {day:12s}:  0 занятий")
        
        print()
        print("📚 Примеры найденных занятий:")
        print()
        
        # Показываем по одному примеру для каждого дня
        shown_days = set()
        count = 0
        for item in items:
            if item['Wochentag'] not in shown_days:
                shown_days.add(item['Wochentag'])
                count += 1
                code_display = f"[{item['VeranstaltungCode']}]" if item['VeranstaltungCode'] else "[-]"
                print(f"  {count}. {item['Wochentag']}, {item['Anfang']}-{item['Ende']}")
                print(f"     {code_display} {item['Veranstaltung']}")
                if item['Dozent']:
                    print(f"     Комната: {item['Raum']}, Преподаватель: {item['Dozent']}")
                else:
                    print(f"     Комната: {item['Raum']}")
                print()
                
                if count >= 5:
                    break


if __name__ == "__main__":
    main()
