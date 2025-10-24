#!/bin/bash

# Скрипт для разработки

set -e

# Цвета для вывода
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}  Schedule PDF Converter - Dev Script${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# Функция проверки Python
check_python() {
    if ! command -v python3 &> /dev/null; then
        echo -e "${RED}Python 3 не найден. Установите Python 3.8+${NC}"
        exit 1
    fi

    version=$(python3 --version | cut -d' ' -f2 | cut -d'.' -f1,2)
    echo -e "${GREEN}✓${NC} Python $version найден"
}

# Функция создания виртуального окружения
setup_venv() {
    if [ ! -d "venv" ]; then
        echo -e "${BLUE}Создание виртуального окружения...${NC}"
        python3 -m venv venv
        echo -e "${GREEN}✓${NC} Виртуальное окружение создано"
    else
        echo -e "${GREEN}✓${NC} Виртуальное окружение уже существует"
    fi
}

# Функция установки зависимостей
install_deps() {
    echo -e "${BLUE}Установка зависимостей...${NC}"
    source venv/bin/activate
    pip install --upgrade pip -q
    pip install -r requirements.txt -q
    echo -e "${GREEN}✓${NC} Зависимости установлены"
}

# Функция запуска сервера
run_server() {
    echo ""
    echo -e "${BLUE}========================================${NC}"
    echo -e "${GREEN}  Запуск сервера разработки...${NC}"
    echo -e "${BLUE}========================================${NC}"
    echo ""
    echo -e "🌐 Сервер: ${GREEN}http://localhost:8000${NC}"
    echo -e "📚 Swagger: ${GREEN}http://localhost:8000/docs${NC}"
    echo -e "📖 ReDoc: ${GREEN}http://localhost:8000/redoc${NC}"
    echo ""
    echo -e "Нажмите ${RED}Ctrl+C${NC} для остановки"
    echo ""

    source venv/bin/activate
    python main.py
}

# Основной процесс
main() {
    check_python
    setup_venv
    install_deps
    run_server
}

# Запуск
main
