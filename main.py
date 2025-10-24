#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FastAPI приложение для конвертации PDF расписаний в JSON
"""

import logging
import tempfile
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, File, UploadFile, HTTPException, status
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn

from schedule_parser import ScheduleParserService, ScheduleItem

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Создание FastAPI приложения
app = FastAPI(
    title="Schedule PDF Converter API",
    description="API для конвертации расписаний занятий из PDF в JSON",
    version="1.0.0"
)

# Настройка CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # В продакшене указать конкретные домены
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Pydantic модели для API
class ScheduleItemResponse(BaseModel):
    """Модель ответа для одного занятия"""
    Wochentag: str = Field(..., description="День недели")
    VeranstaltungCode: str = Field(..., description="Код курса")
    Veranstaltung: str = Field(..., description="Название курса")
    Zyklus: str = Field(..., description="Цикл (например, wöch.)")
    Anfang: str = Field(..., description="Время начала")
    Ende: str = Field(..., description="Время окончания")
    Raum: str = Field(..., description="Номер аудитории")
    Dozent: str = Field(..., description="Имя преподавателя")

    class Config:
        json_schema_extra = {
            "example": {
                "Wochentag": "Montag",
                "VeranstaltungCode": "INF101",
                "Veranstaltung": "Введение в программирование",
                "Zyklus": "wöch.",
                "Anfang": "09:00",
                "Ende": "10:30",
                "Raum": "A-204",
                "Dozent": "Prof. Schmidt"
            }
        }


class StatisticsResponse(BaseModel):
    """Модель ответа со статистикой"""
    total: int = Field(..., description="Общее количество занятий")
    by_day: dict = Field(..., description="Распределение по дням недели")
    days: List[str] = Field(..., description="Список дней с занятиями")


class ScheduleResponse(BaseModel):
    """Основная модель ответа"""
    success: bool = Field(..., description="Успешность операции")
    message: str = Field(..., description="Сообщение о результате")
    statistics: Optional[StatisticsResponse] = Field(None, description="Статистика")
    items: List[ScheduleItemResponse] = Field(..., description="Список занятий")


class ErrorResponse(BaseModel):
    """Модель ответа об ошибке"""
    success: bool = Field(False, description="Успешность операции")
    error: str = Field(..., description="Описание ошибки")
    details: Optional[str] = Field(None, description="Детали ошибки")


# Константы
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
ALLOWED_CONTENT_TYPES = ['application/pdf']


@app.get("/", tags=["Info"], include_in_schema=False)
async def root():
    """Корневой эндпоинт - возвращает HTML интерфейс"""
    index_path = Path(__file__).parent / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return {
        "name": "Schedule PDF Converter API",
        "version": "1.0.0",
        "description": "API для конвертации PDF расписаний в JSON",
        "endpoints": {
            "POST /upload": "Загрузить PDF файл с расписанием",
            "GET /health": "Проверка здоровья сервиса",
            "GET /docs": "Swagger документация",
            "GET /redoc": "ReDoc документация"
        }
    }


@app.get("/health", tags=["Info"])
async def health_check():
    """Проверка здоровья сервиса"""
    return {
        "status": "healthy",
        "service": "schedule-pdf-converter"
    }


@app.post(
    "/upload",
    response_model=ScheduleResponse,
    status_code=status.HTTP_200_OK,
    tags=["Schedule"],
    summary="Загрузить и обработать PDF файл с расписанием",
    responses={
        200: {
            "description": "PDF успешно обработан",
            "model": ScheduleResponse
        },
        400: {
            "description": "Неверный формат файла",
            "model": ErrorResponse
        },
        413: {
            "description": "Файл слишком большой",
            "model": ErrorResponse
        },
        500: {
            "description": "Внутренняя ошибка сервера",
            "model": ErrorResponse
        }
    }
)
async def upload_schedule_pdf(
    file: UploadFile = File(..., description="PDF файл с расписанием")
):
    """
    Загружает PDF файл с расписанием и конвертирует его в JSON

    Args:
        file: PDF файл с расписанием занятий

    Returns:
        JSON с распарсенным расписанием и статистикой

    Raises:
        HTTPException: При ошибках валидации или обработки файла
    """
    logger.info(f"Получен файл: {file.filename}, тип: {file.content_type}")

    # Валидация типа файла
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        logger.warning(f"Неверный тип файла: {file.content_type}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "success": False,
                "error": "Неверный формат файла",
                "details": f"Ожидается PDF файл, получен: {file.content_type}"
            }
        )

    # Проверка расширения файла
    if not file.filename.lower().endswith('.pdf'):
        logger.warning(f"Неверное расширение файла: {file.filename}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "success": False,
                "error": "Неверное расширение файла",
                "details": "Файл должен иметь расширение .pdf"
            }
        )

    try:
        # Читаем содержимое файла
        content = await file.read()
        file_size = len(content)

        logger.info(f"Размер файла: {file_size} байт")

        # Проверка размера файла
        if file_size > MAX_FILE_SIZE:
            logger.warning(f"Файл слишком большой: {file_size} байт")
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail={
                    "success": False,
                    "error": "Файл слишком большой",
                    "details": f"Максимальный размер: {MAX_FILE_SIZE / 1024 / 1024} MB"
                }
            )

        if file_size == 0:
            logger.warning("Получен пустой файл")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "success": False,
                    "error": "Пустой файл",
                    "details": "Загруженный файл не содержит данных"
                }
            )

        # Сохраняем во временный файл
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
            tmp_file.write(content)
            tmp_path = tmp_file.name

        logger.info(f"Файл сохранен во временную директорию: {tmp_path}")

        try:
            # Парсим PDF
            parser = ScheduleParserService()
            items = parser.parse_pdf(tmp_path)

            logger.info(f"Успешно обработано {len(items)} занятий")

            # Получаем статистику
            statistics = parser.get_statistics(items)

            # Формируем ответ
            response = {
                "success": True,
                "message": f"PDF успешно обработан. Найдено {len(items)} занятий.",
                "statistics": statistics,
                "items": [item.to_dict() for item in items]
            }

            return JSONResponse(
                status_code=status.HTTP_200_OK,
                content=response
            )

        finally:
            # Удаляем временный файл
            tmp_file_path = Path(tmp_path)
            if tmp_file_path.exists():
                tmp_file_path.unlink()
                logger.info(f"Временный файл удален: {tmp_path}")

    except HTTPException:
        # Пробрасываем HTTP исключения дальше
        raise

    except ValueError as e:
        # Ошибки валидации и парсинга
        logger.error(f"Ошибка валидации: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "success": False,
                "error": "Ошибка обработки PDF",
                "details": str(e)
            }
        )

    except Exception as e:
        # Неожиданные ошибки
        logger.error(f"Неожиданная ошибка: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "error": "Внутренняя ошибка сервера",
                "details": "Произошла непредвиденная ошибка при обработке файла"
            }
        )


if __name__ == "__main__":
    # Запуск сервера
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
