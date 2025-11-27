"""FastAPI приложение для генерации деловой переписки."""

import logging
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.config import settings
from app.huggingface_client import HuggingFaceClient
from app.prompt_builder import PromptBuilder

# Настройка логирования
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Инициализация FastAPI
app = FastAPI(
    title="ИИ-ассистент для деловой переписки",
    description="Генерация официальных ответов от банка",
    version="1.0.0"
)

# Инициализация компонентов
hf_client = HuggingFaceClient()
prompt_builder = PromptBuilder()

# Монтирование статических файлов
static_path = Path(__file__).parent.parent / "static"
if static_path.exists():
    app.mount("/static", StaticFiles(directory=str(static_path)), name="static")


# Модели данных
class GenerateRequest(BaseModel):
    """Запрос на генерацию ответа."""

    incoming_letter: str = Field(..., min_length=10, description="Текст входящего письма")
    letter_type: str = Field(..., description="Тип письма: government, partner, client")
    tone: str = Field(default="neutral", description="Тон письма: formal, neutral, friendly")
    urgency: str = Field(default="normal", description="Срочность: normal, urgent")

    class Config:
        json_schema_extra = {
            "example": {
                "incoming_letter": "Просим предоставить информацию о...",
                "letter_type": "government",
                "tone": "formal",
                "urgency": "normal"
            }
        }


class GenerateResponse(BaseModel):
    """Ответ с сгенерированным текстом."""

    generated_response: str = Field(..., description="Сгенерированный ответ")
    processing_time: float = Field(..., description="Время обработки в секундах")


class HealthResponse(BaseModel):
    """Ответ health check."""

    status: str = Field(..., description="Статус сервиса")
    hf_model_ready: bool = Field(..., description="Готовность модели Hugging Face")


@app.on_event("startup")
async def startup_event():
    """Инициализация при старте приложения."""
    logger.info("Запуск приложения...")
    
    # Проверка доступности модели Hugging Face
    if hf_client.check_availability():
        logger.info("Приложение готово к работе")
    else:
        logger.warning(
            "Модель Hugging Face недоступна или не загружена. "
            "Приложение запущено, но генерация может не работать."
        )


@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    """Главная страница с формой."""
    index_path = static_path / "index.html"
    if index_path.exists():
        return HTMLResponse(content=index_path.read_text(encoding="utf-8"))
    return HTMLResponse(
        content="<h1>ИИ-ассистент для деловой переписки</h1><p>Веб-интерфейс не найден.</p>",
        status_code=404
    )


@app.get("/health", response_model=HealthResponse)
async def health():
    """
    Health check endpoint.

    Проверяет работоспособность сервиса и готовность модели Hugging Face.
    """
    hf_model_ready = hf_client.check_availability()
    return HealthResponse(
        status="ok" if hf_model_ready else "degraded",
        hf_model_ready=hf_model_ready
    )


@app.post("/api/generate", response_model=GenerateResponse)
async def generate(request: GenerateRequest):
    """
    Генерация ответа на входящее письмо.

    Принимает входящее письмо и параметры, возвращает сгенерированный ответ.
    """
    start_time = time.time()

    try:
        # Валидация типа письма
        valid_types = ["government", "partner", "client"]
        if request.letter_type not in valid_types:
            raise HTTPException(
                status_code=400,
                detail=f"Недопустимый тип письма. Допустимые: {', '.join(valid_types)}"
            )

        # Построение промпта
        logger.info(f"Генерация ответа для типа '{request.letter_type}'")
        prompt = prompt_builder.build_prompt(
            incoming_letter=request.incoming_letter,
            letter_type=request.letter_type,
            tone=request.tone,
            urgency=request.urgency
        )

        # Генерация ответа через Hugging Face
        generated_text = hf_client.generate(
            prompt=prompt,
            temperature=settings.temperature,
            max_tokens=settings.max_tokens,
            top_p=settings.top_p
        )

        processing_time = time.time() - start_time

        logger.info(f"Ответ сгенерирован за {processing_time:.2f} секунд")

        return GenerateResponse(
            generated_response=generated_text,
            processing_time=round(processing_time, 2)
        )

    except ValueError as e:
        logger.error(f"Ошибка валидации: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Ошибка генерации: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка генерации ответа: {str(e)}"
        )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Глобальный обработчик исключений."""
    logger.error(f"Необработанное исключение: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Внутренняя ошибка сервера"}
    )


