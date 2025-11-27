#!/bin/sh
set -e

# Информация о модели Hugging Face
HF_MODEL_NAME="${HF_MODEL_NAME:-mistralai/Mistral-7B-Instruct-v0.1}"
echo "Используется модель Hugging Face: ${HF_MODEL_NAME}"
echo "Модель будет загружена автоматически при первом использовании"
echo "Это может занять несколько минут при первом запуске..."

# Запуск приложения
exec "$@"

