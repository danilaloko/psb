# Инструкция по разворачиванию, сборке и запуску проекта

## Содержание
1. [Разворачивание (Deployment)](#разворачивание-deployment)
2. [Сборка (Build)](#сборка-build)
3. [Запуск (Run)](#запуск-run)
4. [Локальный запуск без Docker](#локальный-запуск-без-docker)
5. [Проверка работоспособности](#проверка-работоспособности)

---

## Разворачивание (Deployment)

### Шаг 1: Установка системных зависимостей

#### Для Linux (Ubuntu/Debian):
```bash
# Обновление списка пакетов
sudo apt-get update

# Установка Docker
sudo apt-get install -y docker.io docker-compose

# Запуск Docker сервиса
sudo systemctl start docker
sudo systemctl enable docker

# Добавление пользователя в группу docker (чтобы не использовать sudo)
sudo usermod -aG docker $USER
# После этого нужно перелогиниться или выполнить:
newgrp docker
```

#### Для Linux (если Docker установлен через snap):
```bash
# Проверка установки
snap list | grep docker

# Если установлен через snap, используйте sudo для команд docker
```

#### Для macOS:
```bash
# Установка через Homebrew
brew install docker docker-compose

# Или скачайте Docker Desktop с официального сайта
```

#### Для Windows:
- Скачайте и установите Docker Desktop с официального сайта
- Убедитесь, что включена опция WSL 2

### Шаг 2: Получение кода проекта

```bash
# Если проект в Git репозитории
git clone <repository-url>
cd psb

# Или если код уже есть локально
cd /home/danlocked/projects/psb
```

### Шаг 3: Настройка переменных окружения (опционально)

Создайте файл `.env` в корне проекта для переопределения настроек по умолчанию:

```bash
cat > .env << EOF
# Ollama настройки
MODEL_NAME=llama2
OLLAMA_TIMEOUT=180

# Сервер настройки
SERVER_HOST=0.0.0.0
SERVER_PORT=8000

# Параметры генерации
TEMPERATURE=0.4
MAX_TOKENS=1500
TOP_P=0.9

# Логирование
LOG_LEVEL=INFO
EOF
```

**Примечание:** Если файл `.env` не создан, будут использованы значения по умолчанию из `docker-compose.yml`.

### Шаг 4: Проверка конфигурационных файлов

Убедитесь, что присутствуют необходимые файлы:
- `config/prompts.yaml` - шаблоны промптов для генерации писем
- `requirements.txt` - Python зависимости
- `Dockerfile` - конфигурация Docker образа
- `docker-compose.yml` - конфигурация Docker Compose
- `docker-entrypoint.sh` - скрипт инициализации контейнера

**Примечание:** Настройки приложения задаются через переменные окружения (`.env` файл) или значения по умолчанию в коде. Файл `settings.yaml` не используется.

---

## Сборка (Build)

### Способ 1: Сборка через Docker Compose (рекомендуется)

Docker Compose автоматически соберёт образ при первом запуске:

```bash
# Сборка образа (выполняется автоматически при первом запуске)
docker-compose build

# Или с пересборкой без кэша (если нужно обновить зависимости)
docker-compose build --no-cache
```

**Что происходит при сборке:**
1. Создаётся базовый образ на основе `python:3.12-slim`
2. Устанавливаются системные зависимости (curl)
3. Копируется `requirements.txt` и устанавливаются Python пакеты
4. Копируются файлы приложения (`app/`, `static/`, `config/`, `main.py`)
5. Копируется и настраивается `docker-entrypoint.sh`
6. Создаётся непривилегированный пользователь `appuser`
7. Настраиваются права доступа
8. Настраивается health check

### Способ 2: Ручная сборка Docker образа

```bash
# Сборка образа с тегом
docker build -t ai-assistant:latest .

# Просмотр созданных образов
docker images | grep ai-assistant
```

### Проверка собранного образа

```bash
# Просмотр информации об образе
docker inspect ai-assistant:latest

# Тестовый запуск контейнера
docker run --rm ai-assistant:latest python --version
```

---

## Запуск (Run)

### Способ 1: Запуск через Docker Compose (рекомендуется)

#### Первый запуск:

```bash
# Запуск всех сервисов в фоновом режиме
docker-compose up -d

# Или с выводом логов в консоль (для первого запуска рекомендуется)
docker-compose up
```

**Что происходит при запуске:**

1. **Запуск сервиса Ollama:**
   - Загружается образ `ollama/ollama:latest`
   - Создаётся volume `ollama-data` для хранения моделей
   - Запускается контейнер `ollama-service`
   - Выполняется health check (проверка доступности Ollama)

2. **Запуск приложения ai-assistant:**
   - Ожидается готовность сервиса Ollama (через `depends_on`)
   - Выполняется `docker-entrypoint.sh`, который:
     - Ожидает доступности Ollama API
     - Проверяет наличие модели (по умолчанию `llama2`)
     - Загружает модель автоматически, если её нет (может занять 5-15 минут)
   - Запускается FastAPI приложение на порту 8000

#### Последующие запуски:

```bash
# Запуск уже собранных контейнеров
docker-compose up -d

# Просмотр статуса сервисов
docker-compose ps

# Просмотр логов
docker-compose logs -f ai-assistant
docker-compose logs -f ollama
```

### Способ 2: Запуск отдельных контейнеров

#### Запуск только Ollama:

```bash
docker run -d \
  --name ollama-service \
  -v ollama-data:/root/.ollama \
  ollama/ollama:latest
```

#### Запуск приложения (если Ollama уже запущен):

```bash
docker run -d \
  --name ai-assistant \
  -p 8000:8000 \
  -e OLLAMA_HOST=http://host.docker.internal:11434 \
  -e MODEL_NAME=llama2 \
  --link ollama-service:ollama \
  ai-assistant:latest
```

### Управление сервисами

```bash
# Остановка всех сервисов
docker-compose stop

# Остановка и удаление контейнеров (данные в volumes сохраняются)
docker-compose down

# Остановка и удаление контейнеров с volumes (удалит модели Ollama)
docker-compose down -v

# Перезапуск сервисов
docker-compose restart

# Перезапуск конкретного сервиса
docker-compose restart ai-assistant

# Просмотр использования ресурсов
docker-compose top
```

---

## Локальный запуск без Docker

### Шаг 1: Установка Python

```bash
# Проверка версии Python (требуется 3.12+)
python3 --version

# Если Python не установлен (Ubuntu/Debian)
sudo apt-get install python3.12 python3.12-venv python3-pip
```

### Шаг 2: Создание виртуального окружения

```bash
# Создание виртуального окружения
python3 -m venv venv

# Активация виртуального окружения
# Linux/Mac:
source venv/bin/activate

# Windows:
venv\Scripts\activate
```

### Шаг 3: Установка зависимостей

```bash
# Установка Python пакетов
pip install --upgrade pip
pip install -r requirements.txt
```

### Шаг 4: Установка и запуск Ollama

```bash
# Установка Ollama (Linux)
curl -fsSL https://ollama.com/install.sh | sh

# Запуск Ollama сервиса
ollama serve

# В другом терминале: загрузка модели
ollama pull llama2
```

### Шаг 5: Настройка переменных окружения

```bash
# Экспорт переменных окружения
export OLLAMA_HOST=http://localhost:11434
export MODEL_NAME=llama2
export SERVER_HOST=0.0.0.0
export SERVER_PORT=8000
```

Или создайте файл `.env` и используйте `python-dotenv` (нужно добавить в requirements.txt).

### Шаг 6: Запуск приложения

```bash
# Запуск через main.py
python main.py

# Или через uvicorn напрямую (с автоперезагрузкой для разработки)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

---

## Проверка работоспособности

### Шаг 1: Проверка статуса контейнеров

```bash
# Проверка запущенных контейнеров
docker-compose ps

# Должны быть запущены оба сервиса:
# - ollama-service (healthy)
# - ai-assistant (healthy)
```

### Шаг 2: Проверка логов

```bash
# Логи приложения
docker-compose logs ai-assistant

# Логи Ollama
docker-compose logs ollama

# Следить за логами в реальном времени
docker-compose logs -f ai-assistant
```

### Шаг 3: Health Check API

```bash
# Проверка здоровья приложения
curl http://localhost:8000/health

# Ожидаемый ответ:
# {
#   "status": "ok",
#   "ollama_available": true
# }
```

### Шаг 4: Проверка веб-интерфейса

Откройте в браузере: **http://localhost:8000**

Должен открыться веб-интерфейс с формой для генерации писем.

### Шаг 5: Тестовая генерация через API

```bash
# Тестовый запрос на генерацию
curl -X POST http://localhost:8000/api/generate \
  -H "Content-Type: application/json" \
  -d '{
    "incoming_letter": "Просим предоставить информацию о балансе счета",
    "letter_type": "government",
    "tone": "formal",
    "urgency": "normal"
  }'
```

### Шаг 6: Проверка доступности Ollama

```bash
# Проверка списка моделей в Ollama
docker-compose exec ollama ollama list

# Или если Ollama запущен локально
ollama list
```

---

## Типичные проблемы и решения

### Проблема: Порт 8000 занят

**Решение:**
```bash
# Изменить порт в .env файле
SERVER_PORT=8001

# Или остановить процесс, использующий порт
sudo lsof -i :8000
sudo kill -9 <PID>
```

### Проблема: Модель не загружается

**Решение:**
```bash
# Проверка интернет-соединения
ping 8.8.8.8

# Ручная загрузка модели
docker-compose exec ollama ollama pull llama2

# Проверка доступных моделей
docker-compose exec ollama ollama list
```

### Проблема: Ollama недоступен

**Решение:**
```bash
# Перезапуск Ollama сервиса
docker-compose restart ollama

# Проверка логов
docker-compose logs ollama

# Проверка health check
docker-compose exec ollama ollama list
```

### Проблема: Контейнер не запускается

**Решение:**
```bash
# Просмотр подробных логов
docker-compose logs --tail=100 ai-assistant

# Пересборка образа
docker-compose build --no-cache

# Удаление и пересоздание контейнеров
docker-compose down
docker-compose up -d
```

---

## Дополнительные команды

### Очистка

```bash
# Удаление остановленных контейнеров
docker-compose rm

# Удаление неиспользуемых образов
docker image prune

# Удаление неиспользуемых volumes (осторожно!)
docker volume prune
```

### Обновление

```bash
# Обновление образа Ollama
docker-compose pull ollama

# Пересборка приложения после изменений в коде
docker-compose build ai-assistant
docker-compose up -d ai-assistant
```

### Резервное копирование

```bash
# Сохранение моделей Ollama
docker run --rm -v ollama-data:/data -v $(pwd):/backup \
  alpine tar czf /backup/ollama-backup.tar.gz -C /data .

# Восстановление моделей
docker run --rm -v ollama-data:/data -v $(pwd):/backup \
  alpine tar xzf /backup/ollama-backup.tar.gz -C /data
```

---

## Краткая шпаргалка

```bash
# Полный цикл разворачивания с нуля
git clone <repo> && cd psb
docker-compose up -d
docker-compose logs -f ai-assistant

# Остановка
docker-compose down

# Перезапуск
docker-compose restart

# Просмотр статуса
docker-compose ps
curl http://localhost:8000/health
```

