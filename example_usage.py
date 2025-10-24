#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Примеры использования API Schedule PDF Converter
"""

import requests
import json
from pathlib import Path


def example_1_simple_upload():
    """Простой пример загрузки PDF"""
    print("=" * 60)
    print("Пример 1: Простая загрузка PDF файла")
    print("=" * 60)

    # URL API
    api_url = "http://localhost:8000/upload"

    # Путь к PDF файлу
    pdf_path = "schedule.pdf"  # Замените на ваш файл

    # Проверяем существование файла
    if not Path(pdf_path).exists():
        print(f"❌ Файл {pdf_path} не найден")
        print("   Укажите корректный путь к PDF файлу")
        return

    # Открываем и загружаем файл
    with open(pdf_path, 'rb') as f:
        files = {'file': f}
        response = requests.post(api_url, files=files)

    # Обрабатываем ответ
    if response.status_code == 200:
        data = response.json()
        print(f"✓ Успех!")
        print(f"  Найдено занятий: {data['statistics']['total']}")
        print(f"  Дней недели: {len(data['statistics']['days'])}")
    else:
        print(f"❌ Ошибка: {response.status_code}")
        print(f"   {response.json()}")


def example_2_with_error_handling():
    """Пример с обработкой ошибок"""
    print("\n" + "=" * 60)
    print("Пример 2: Загрузка с обработкой ошибок")
    print("=" * 60)

    api_url = "http://localhost:8000/upload"
    pdf_path = "schedule.pdf"

    try:
        # Проверяем доступность сервера
        health = requests.get("http://localhost:8000/health", timeout=3)
        if health.status_code != 200:
            raise Exception("Сервер недоступен")

        print("✓ Сервер доступен")

        # Загружаем файл
        with open(pdf_path, 'rb') as f:
            files = {'file': (Path(pdf_path).name, f, 'application/pdf')}
            response = requests.post(api_url, files=files, timeout=30)

        response.raise_for_status()
        data = response.json()

        # Выводим детальную информацию
        print(f"\n📊 Статистика:")
        print(f"   Всего занятий: {data['statistics']['total']}")

        print(f"\n📅 По дням недели:")
        for day, count in data['statistics']['by_day'].items():
            print(f"   {day:12s}: {count:2d} занятий")

        # Сохраняем результат
        output_file = "result.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        print(f"\n💾 Результат сохранен в: {output_file}")

    except requests.exceptions.ConnectionError:
        print("❌ Не удалось подключиться к серверу")
        print("   Запустите сервер: python main.py")
    except FileNotFoundError:
        print(f"❌ Файл {pdf_path} не найден")
    except requests.exceptions.HTTPError as e:
        print(f"❌ HTTP ошибка: {e}")
        print(f"   {response.json()}")
    except Exception as e:
        print(f"❌ Ошибка: {e}")


def example_3_filter_by_day():
    """Пример фильтрации занятий по дню недели"""
    print("\n" + "=" * 60)
    print("Пример 3: Фильтрация по дню недели")
    print("=" * 60)

    api_url = "http://localhost:8000/upload"
    pdf_path = "schedule.pdf"

    if not Path(pdf_path).exists():
        print(f"❌ Файл {pdf_path} не найден")
        return

    with open(pdf_path, 'rb') as f:
        files = {'file': f}
        response = requests.post(api_url, files=files)

    if response.status_code == 200:
        data = response.json()

        # Фильтруем занятия по понедельникам
        monday_classes = [
            item for item in data['items']
            if item['Wochentag'] == 'Montag'
        ]

        print(f"📅 Занятия в понедельник ({len(monday_classes)} шт.):\n")

        for i, item in enumerate(monday_classes, 1):
            code = f"[{item['VeranstaltungCode']}]" if item['VeranstaltungCode'] else "[-]"
            print(f"{i}. {item['Anfang']}-{item['Ende']}")
            print(f"   {code} {item['Veranstaltung']}")
            print(f"   Комната: {item['Raum']}")
            if item['Dozent']:
                print(f"   Преподаватель: {item['Dozent']}")
            print()


def example_4_export_to_csv():
    """Пример экспорта в CSV"""
    print("\n" + "=" * 60)
    print("Пример 4: Экспорт в CSV")
    print("=" * 60)

    import csv

    api_url = "http://localhost:8000/upload"
    pdf_path = "schedule.pdf"

    if not Path(pdf_path).exists():
        print(f"❌ Файл {pdf_path} не найден")
        return

    with open(pdf_path, 'rb') as f:
        files = {'file': f}
        response = requests.post(api_url, files=files)

    if response.status_code == 200:
        data = response.json()

        # Экспортируем в CSV
        csv_file = "schedule.csv"
        with open(csv_file, 'w', encoding='utf-8', newline='') as f:
            if data['items']:
                fieldnames = data['items'][0].keys()
                writer = csv.DictWriter(f, fieldnames=fieldnames)

                writer.writeheader()
                writer.writerows(data['items'])

        print(f"✓ Экспортировано {len(data['items'])} занятий в {csv_file}")


def main():
    """Основная функция"""
    print("\n" + "🎓" * 30)
    print("  Примеры использования Schedule PDF Converter API")
    print("🎓" * 30 + "\n")

    # Запускаем примеры
    example_1_simple_upload()
    example_2_with_error_handling()
    example_3_filter_by_day()
    example_4_export_to_csv()

    print("\n" + "=" * 60)
    print("✓ Все примеры выполнены")
    print("=" * 60)


if __name__ == "__main__":
    main()
