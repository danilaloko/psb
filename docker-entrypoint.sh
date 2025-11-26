#!/bin/sh
set -e

# Ожидание доступности Ollama
echo "Ожидание Ollama..."
OLLAMA_HOST="${OLLAMA_HOST:-http://ollama:11434}"
until curl -f "${OLLAMA_HOST}/api/tags" > /dev/null 2>&1; do
    echo "Ожидание Ollama..."
    sleep 2
done

# Проверка и загрузка модели если нужно
MODEL_NAME="${MODEL_NAME:-llama2}"
echo "Проверка наличия модели ${MODEL_NAME}..."

# Проверка наличия модели
if curl -s "${OLLAMA_HOST}/api/tags" | grep -q "\"${MODEL_NAME}\""; then
    MODEL_EXISTS="yes"
else
    MODEL_EXISTS="no"
fi

if [ "$MODEL_EXISTS" != "yes" ]; then
    echo "Загрузка модели ${MODEL_NAME}... (это может занять несколько минут)"
    curl -X POST "${OLLAMA_HOST}/api/pull" \
        -H "Content-Type: application/json" \
        -d "{\"name\": \"${MODEL_NAME}\"}" || {
        echo "Ошибка при загрузке модели. Продолжаем запуск..."
    }
    echo ""
    echo "Модель ${MODEL_NAME} загружена (или уже была загружена)"
else
    echo "Модель ${MODEL_NAME} уже загружена"
fi

# Запуск приложения
exec "$@"

