FROM python:3.12-slim

# Установка системных зависимостей
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Рабочая директория
WORKDIR /app

# Копирование и установка зависимостей
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копирование кода приложения и скриптов
COPY app/ ./app/
COPY static/ ./static/
COPY config/ ./config/
COPY main.py .
COPY docker-entrypoint.sh /app/

# Создание непривилегированного пользователя и настройка прав
RUN useradd -m -u 1000 appuser && \
    chmod +x /app/docker-entrypoint.sh && \
    chown -R appuser:appuser /app
USER appuser

# Открытие порта
EXPOSE 8000

# Health check (увеличен start-period для загрузки модели Hugging Face)
HEALTHCHECK --interval=30s --timeout=10s --start-period=120s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

ENTRYPOINT ["/app/docker-entrypoint.sh"]
CMD ["python", "main.py"]
