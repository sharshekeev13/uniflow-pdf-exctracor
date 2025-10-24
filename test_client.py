#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Пример клиента для тестирования API
"""

import requests
import json
import sys
from pathlib import Path


def test_upload_pdf(pdf_path: str, api_url: str = "http://localhost:8000"):
    """
    Тестирует загрузку PDF файла в API

    Args:
        pdf_path: Путь к PDF файлу
        api_url: URL API сервера
    """
    # Проверяем существование файла
    pdf_file = Path(pdf_path)
    if not pdf_file.exists():
        print(f"Ошибка: Файл {pdf_path} не найден")
        return False

    print(f"{'='*70}")
    print(f"  Тестирование API загрузки PDF")
    print(f"{'='*70}")
    print()
    print(f"📄 Файл: {pdf_file.name}")
    print(f"📊 Размер: {pdf_file.stat().st_size / 1024:.2f} KB")
    print(f"🌐 API URL: {api_url}/upload")
    print()

    try:
        # Открываем файл для загрузки
        with open(pdf_path, 'rb') as f:
            files = {'file': (pdf_file.name, f, 'application/pdf')}

            print("⏳ Отправка запроса...")
            response = requests.post(f"{api_url}/upload", files=files)

        print(f"✓ Получен ответ: HTTP {response.status_code}")
        print()

        # Обрабатываем ответ
        if response.status_code == 200:
            data = response.json()

            print(f"{'='*70}")
            print(f"  ✓ Успешно обработано!")
            print(f"{'='*70}")
            print()

            # Выводим статистику
            if 'statistics' in data:
                stats = data['statistics']
                print(f"📊 Статистика:")
                print(f"   Всего занятий: {stats['total']}")
                print()

                if 'by_day' in stats:
                    print(f"📅 Распределение по дням недели:")
                    for day, count in stats['by_day'].items():
                        print(f"   {day:12s}: {count:2d} занятий")
                    print()

            # Выводим примеры занятий
            if 'items' in data and data['items']:
                items = data['items']
                print(f"📚 Примеры найденных занятий (первые 5):")
                print()

                for i, item in enumerate(items[:5], 1):
                    code_display = f"[{item['VeranstaltungCode']}]" if item['VeranstaltungCode'] else "[-]"
                    print(f"  {i}. {item['Wochentag']}, {item['Anfang']}-{item['Ende']}")
                    print(f"     {code_display} {item['Veranstaltung']}")
                    if item.get('Dozent'):
                        print(f"     Комната: {item['Raum']}, Преподаватель: {item['Dozent']}")
                    else:
                        print(f"     Комната: {item['Raum']}")
                    print()

            # Сохраняем результат в файл
            output_path = "schedule_output.json"
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            print(f"💾 Результат сохранен в: {output_path}")
            print()

            return True

        else:
            # Ошибка
            print(f"{'='*70}")
            print(f"  ✗ Ошибка обработки")
            print(f"{'='*70}")
            print()

            try:
                error_data = response.json()
                print(f"❌ Код ошибки: {response.status_code}")

                if isinstance(error_data, dict):
                    if 'detail' in error_data:
                        detail = error_data['detail']
                        if isinstance(detail, dict):
                            print(f"❌ Ошибка: {detail.get('error', 'Неизвестная ошибка')}")
                            if 'details' in detail:
                                print(f"   Детали: {detail['details']}")
                        else:
                            print(f"❌ Ошибка: {detail}")
                    else:
                        print(f"❌ Ответ: {json.dumps(error_data, ensure_ascii=False, indent=2)}")
            except:
                print(f"❌ Ответ сервера: {response.text}")

            print()
            return False

    except requests.exceptions.ConnectionError:
        print(f"❌ Ошибка: Не удалось подключиться к серверу {api_url}")
        print(f"   Убедитесь, что сервер запущен командой:")
        print(f"   python main.py")
        print()
        return False

    except Exception as e:
        print(f"❌ Неожиданная ошибка: {str(e)}")
        print()
        return False


def test_health_check(api_url: str = "http://localhost:8000"):
    """
    Проверяет здоровье сервиса

    Args:
        api_url: URL API сервера
    """
    try:
        print(f"🏥 Проверка здоровья сервиса...")
        response = requests.get(f"{api_url}/health", timeout=5)

        if response.status_code == 200:
            data = response.json()
            print(f"✓ Сервис работает: {data.get('status', 'unknown')}")
            return True
        else:
            print(f"✗ Сервис вернул код {response.status_code}")
            return False

    except requests.exceptions.ConnectionError:
        print(f"✗ Сервис недоступен на {api_url}")
        return False
    except Exception as e:
        print(f"✗ Ошибка: {str(e)}")
        return False


def main():
    """Основная функция"""
    api_url = "http://localhost:8000"

    # Проверяем аргументы
    if len(sys.argv) < 2:
        print("Использование: python test_client.py <путь_к_pdf_файлу>")
        print()
        print("Пример:")
        print("  python test_client.py schedule.pdf")
        print("  python test_client.py /path/to/Lehrveranstaltungsplan_2025.pdf")
        sys.exit(1)

    pdf_path = sys.argv[1]

    # Сначала проверяем здоровье сервиса
    print()
    if not test_health_check(api_url):
        print()
        print("Запустите сервер командой:")
        print("  python main.py")
        print()
        sys.exit(1)

    print()

    # Тестируем загрузку
    success = test_upload_pdf(pdf_path, api_url)

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
