#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Сервис для парсинга расписания из PDF файлов
"""

import pdfplumber
import re
from typing import List, Dict, Optional, BinaryIO, Union, Tuple
from dataclasses import dataclass, asdict
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


@dataclass
class ScheduleItem:
    """Модель данных занятия"""
    Wochentag: str
    VeranstaltungCode: str
    Veranstaltung: str
    Zyklus: str
    Anfang: str
    Ende: str
    Raum: str
    Dozent: str

    def to_dict(self) -> dict:
        return asdict(self)


class ScheduleParserService:
    """Сервис для парсинга расписания занятий из PDF"""

    DAYS_OF_WEEK = ['Montag', 'Dienstag', 'Mittwoch', 'Donnerstag', 'Freitag']
    REQUIRED_COLUMNS = ['anfang', 'ende', 'veranstaltung', 'raum']

    def __init__(self):
        self.last_day = ""
        self.last_col_indices = {}

    @staticmethod
    def extract_course_code(veranstaltung: str) -> Tuple[str, str]:
        """
        Извлекает код курса из названия курса

        Args:
            veranstaltung: Название курса

        Returns:
            Кортеж (код, название)
        """
        if not veranstaltung:
            return "", ""

        veranstaltung = ' '.join(veranstaltung.split())

        match = re.match(r'^([A-Z]+\d+)\s+(.+)$', veranstaltung.strip())
        if match:
            return match.group(1), match.group(2).strip()
        return "", veranstaltung.strip()

    @staticmethod
    def clean_text(text: Optional[str]) -> str:
        """
        Очищает текст от лишних пробелов и переносов строк

        Args:
            text: Исходный текст

        Returns:
            Очищенный текст
        """
        if text is None:
            return ""
        return ' '.join(text.split())

    def _validate_time_format(self, time_str: str) -> bool:
        """Проверяет формат времени"""
        return bool(re.match(r'\d{1,2}:\d{2}', time_str))

    def _extract_column_indices(self, header: List[str]) -> Dict[str, int]:
        """
        Извлекает индексы колонок из заголовка

        Args:
            header: Строка заголовка

        Returns:
            Словарь с индексами колонок
        """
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

    def _parse_table_row(self, row: List[str], current_day: str, col_indices: Dict[str, int]) -> Optional[ScheduleItem]:
        """
        Парсит одну строку таблицы

        Args:
            row: Строка таблицы
            current_day: Текущий день недели
            col_indices: Индексы колонок

        Returns:
            ScheduleItem или None если строка невалидна
        """
        if not row or len(row) <= max(col_indices.values()):
            return None

        zyklus = self.clean_text(row[col_indices.get('zyklus', 0)])
        anfang = self.clean_text(row[col_indices.get('anfang', 1)])
        ende = self.clean_text(row[col_indices.get('ende', 2)])
        veranstaltung = self.clean_text(row[col_indices.get('veranstaltung', 3)])
        raum = self.clean_text(row[col_indices.get('raum', 4)])
        dozent = self.clean_text(row[col_indices.get('dozent', 5)]) if 'dozent' in col_indices else ""

        # Валидация данных
        if not anfang or not ende or not veranstaltung:
            return None

        if not self._validate_time_format(anfang):
            return None

        # Если цикл пустой, используем "wöch." по умолчанию
        if not zyklus:
            zyklus = "wöch."

        code, veranstaltung_name = self.extract_course_code(veranstaltung)

        return ScheduleItem(
            Wochentag=current_day,
            VeranstaltungCode=code,
            Veranstaltung=veranstaltung_name,
            Zyklus=zyklus,
            Anfang=anfang,
            Ende=ende,
            Raum=raum,
            Dozent=dozent
        )

    def _parse_table_with_headers(
        self,
        table: List[List[str]],
        start_row: int,
        end_row: int,
        current_day: str,
        col_indices: Dict[str, int]
    ) -> List[ScheduleItem]:
        """
        Парсит таблицу с известными индексами колонок

        Args:
            table: Таблица данных
            start_row: Начальная строка
            end_row: Конечная строка
            current_day: Текущий день недели
            col_indices: Индексы колонок

        Returns:
            Список занятий
        """
        items = []

        for row_idx in range(start_row, end_row):
            if row_idx >= len(table):
                break

            item = self._parse_table_row(table[row_idx], current_day, col_indices)
            if item:
                items.append(item)

        return items

    def _find_day_sections(self, table: List[List[str]]) -> List[tuple]:
        """
        Находит секции дней недели в таблице

        Args:
            table: Таблица данных

        Returns:
            Список кортежей (day, header_idx, start_idx, end_idx)
        """
        sections = []
        i = 0

        while i < len(table):
            row = table[i]

            # Проверяем, является ли это день недели
            if row and row[0] and row[0].strip() in self.DAYS_OF_WEEK:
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
                            if table[j] and table[j][0] and table[j][0].strip() in self.DAYS_OF_WEEK:
                                end_idx = j
                                break

                        sections.append((day, header_idx, start_idx, end_idx))
                        i = end_idx
                        continue

            i += 1

        return sections

    def parse_pdf(self, pdf_source: Union[str, Path, BinaryIO]) -> List[ScheduleItem]:
        """
        Парсит PDF файл с расписанием

        Args:
            pdf_source: Путь к PDF файлу или файловый объект

        Returns:
            Список занятий

        Raises:
            ValueError: Если PDF файл не может быть прочитан
            FileNotFoundError: Если файл не найден
        """
        all_items = []

        try:
            with pdfplumber.open(pdf_source) as pdf:
                for page_num, page in enumerate(pdf.pages):
                    logger.info(f"Обработка страницы {page_num + 1}...")

                    tables = page.extract_tables()

                    for t_idx, table in enumerate(tables):
                        if not table or len(table) < 1:
                            continue

                        # Ищем секции с днями недели
                        sections = self._find_day_sections(table)

                        # Если нет секций, это может быть продолжение
                        if not sections and self.last_day and self.last_col_indices:
                            logger.info(f"  Таблица {t_idx + 1}: продолжение {self.last_day}")
                            items = self._parse_table_with_headers(
                                table, 0, len(table), self.last_day, self.last_col_indices
                            )
                            all_items.extend(items)
                            logger.info(f"    - Добавлено {len(items)} занятий")
                            continue

                        # Обрабатываем каждую секцию
                        for day, header_idx, start_idx, end_idx in sections:
                            header = table[header_idx]

                            # Определяем индексы колонок
                            col_indices = self._extract_column_indices(header)

                            # Проверяем наличие обязательных колонок
                            if not all(col in col_indices for col in self.REQUIRED_COLUMNS):
                                logger.warning(f"Пропуск секции {day}: отсутствуют обязательные колонки")
                                continue

                            # Сохраняем для возможного продолжения
                            self.last_day = day
                            self.last_col_indices = col_indices

                            items = self._parse_table_with_headers(
                                table, start_idx, end_idx, day, col_indices
                            )
                            all_items.extend(items)
                            logger.info(f"  Секция {day}: найдено {len(items)} занятий")

        except FileNotFoundError:
            logger.error(f"PDF файл не найден: {pdf_source}")
            raise
        except Exception as e:
            logger.error(f"Ошибка при парсинге PDF: {str(e)}")
            raise ValueError(f"Не удалось обработать PDF файл: {str(e)}")

        return all_items

    def get_statistics(self, items: List[ScheduleItem]) -> Dict:
        """
        Получает статистику по занятиям

        Args:
            items: Список занятий

        Returns:
            Словарь со статистикой
        """
        days_count = {}
        for item in items:
            day = item.Wochentag
            days_count[day] = days_count.get(day, 0) + 1

        return {
            "total": len(items),
            "by_day": days_count,
            "days": list(days_count.keys())
        }
