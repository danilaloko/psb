"""Клиент для работы с Ollama API."""

import logging
from typing import Optional

import requests

from app.config import settings

logger = logging.getLogger(__name__)


class OllamaClient:
    """Клиент для взаимодействия с Ollama API."""

    def __init__(
        self,
        host: Optional[str] = None,
        model: Optional[str] = None,
        timeout: Optional[int] = None
    ):
        """
        Инициализация клиента Ollama.

        Args:
            host: Адрес Ollama сервиса
            model: Название модели
            timeout: Таймаут запросов в секундах
        """
        self.host = host or settings.ollama_host
        self.model = model or settings.model_name
        self.timeout = timeout or settings.ollama_timeout
        self.base_url = f"{self.host.rstrip('/')}/api"

    def check_availability(self) -> bool:
        """
        Проверка доступности Ollama и наличия модели.

        Returns:
            True если Ollama доступен и модель существует
        """
        try:
            # Проверка доступности Ollama
            response = requests.get(
                f"{self.base_url}/tags",
                timeout=self.timeout
            )
            if response.status_code != 200:
                logger.error(f"Ollama недоступен: статус {response.status_code}")
                return False

            # Проверка наличия модели
            models = response.json().get("models", [])
            model_names = [m.get("name", "") for m in models]
            
            if self.model not in model_names:
                logger.warning(
                    f"Модель '{self.model}' не найдена. "
                    f"Доступные модели: {', '.join(model_names)}"
                )
                return False

            logger.info(f"Ollama доступен, модель '{self.model}' найдена")
            return True

        except requests.exceptions.RequestException as e:
            logger.error(f"Ошибка подключения к Ollama: {e}")
            return False

    def generate(
        self,
        prompt: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        top_p: Optional[float] = None
    ) -> str:
        """
        Генерация текста через Ollama API.

        Args:
            prompt: Промпт для генерации
            temperature: Температура генерации
            max_tokens: Максимальное количество токенов
            top_p: Top-p параметр

        Returns:
            Сгенерированный текст

        Raises:
            requests.exceptions.RequestException: При ошибке запроса
            ValueError: При ошибке генерации
        """
        temperature = temperature or settings.temperature
        max_tokens = max_tokens or settings.max_tokens
        top_p = top_p or settings.top_p

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
                "top_p": top_p,
            }
        }

        try:
            logger.debug(f"Отправка запроса в Ollama: модель={self.model}")
            response = requests.post(
                f"{self.base_url}/generate",
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()

            result = response.json()
            generated_text = result.get("response", "").strip()

            if not generated_text:
                raise ValueError("Пустой ответ от Ollama")

            logger.debug(f"Получен ответ длиной {len(generated_text)} символов")
            return generated_text

        except requests.exceptions.Timeout:
            logger.error(f"Таймаут запроса к Ollama (>{self.timeout}с)")
            raise
        except requests.exceptions.RequestException as e:
            logger.error(f"Ошибка запроса к Ollama: {e}")
            raise
        except (KeyError, ValueError) as e:
            logger.error(f"Ошибка обработки ответа от Ollama: {e}")
            raise ValueError(f"Ошибка генерации: {e}")


