#!/bin/bash
# Скрипт инициализации Ollama - загрузка модели если её нет

set -e

OLLAMA_HOST="${OLLAMA_HOST:-http://ollama:11434}"
MODEL_NAME="${MODEL_NAME:-llama2}"

echo "Проверка доступности Ollama..."
until curl -f "${OLLAMA_HOST}/api/tags" > /dev/null 2>&1; do
    echo "Ожидание Ollama..."
    sleep 2
done

echo "Проверка наличия модели ${MODEL_NAME}..."
MODEL_EXISTS=$(curl -s "${OLLAMA_HOST}/api/tags" | grep -q "\"${MODEL_NAME}\"" && echo "yes" || echo "no")

if [ "$MODEL_EXISTS" != "yes" ]; then
    echo "Загрузка модели ${MODEL_NAME}..."
    curl -X POST "${OLLAMA_HOST}/api/pull" -d "{\"name\": \"${MODEL_NAME}\"}"
    echo "Модель ${MODEL_NAME} загружена"
else
    echo "Модель ${MODEL_NAME} уже загружена"
fi


