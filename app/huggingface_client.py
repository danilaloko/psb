"""Клиент для работы с Hugging Face моделями."""

import logging
from typing import Optional

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline

from app.config import settings

logger = logging.getLogger(__name__)


class HuggingFaceClient:
    """Клиент для взаимодействия с Hugging Face моделями."""

    def __init__(
        self,
        model_name: Optional[str] = None,
        device: Optional[str] = None
    ):
        """
        Инициализация клиента Hugging Face.

        Args:
            model_name: Название модели из Hugging Face Hub
            device: Устройство для запуска (cpu/cuda)
        """
        self.model_name = model_name or settings.hf_model_name
        self.device = device or settings.hf_device
        
        # Определение устройства автоматически, если не указано
        if self.device == "auto":
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        
        self.tokenizer = None
        self.model = None
        self.generator = None
        self._model_loaded = False

    def _load_model(self) -> None:
        """Загрузка модели и токенизатора."""
        if self._model_loaded:
            return

        try:
            logger.info(f"Загрузка модели '{self.model_name}' на устройство '{self.device}'...")
            
            # Подготовка параметров для загрузки
            load_kwargs = {
                "trust_remote_code": True
            }
            if settings.hf_cache_dir:
                load_kwargs["cache_dir"] = str(settings.hf_cache_dir)
            
            # Загрузка токенизатора
            self.tokenizer = AutoTokenizer.from_pretrained(
                self.model_name,
                **load_kwargs
            )
            
            # Добавление pad_token если его нет
            if self.tokenizer.pad_token is None:
                self.tokenizer.pad_token = self.tokenizer.eos_token

            # Загрузка модели
            model_kwargs = {
                **load_kwargs,
                "torch_dtype": torch.float16 if self.device == "cuda" else torch.float32,
                "trust_remote_code": True,
                "low_cpu_mem_usage": True
            }
            if self.device == "cuda":
                model_kwargs["device_map"] = "auto"
            
            self.model = AutoModelForCausalLM.from_pretrained(
                self.model_name,
                **model_kwargs
            )

            # Перемещение модели на устройство, если не используется device_map
            if self.device == "cpu" and hasattr(self.model, "to"):
                self.model = self.model.to(self.device)

            # Создание pipeline для генерации
            self.generator = pipeline(
                "text-generation",
                model=self.model,
                tokenizer=self.tokenizer,
                device=0 if self.device == "cuda" else -1
            )

            self._model_loaded = True
            logger.info(f"Модель '{self.model_name}' успешно загружена")

        except Exception as e:
            logger.error(f"Ошибка загрузки модели: {e}", exc_info=True)
            raise

    def check_availability(self) -> bool:
        """
        Проверка доступности модели.

        Returns:
            True если модель загружена и готова к использованию
        """
        try:
            if not self._model_loaded:
                self._load_model()
            
            if self.model is None or self.tokenizer is None or self.generator is None:
                logger.error("Модель не загружена")
                return False

            logger.debug(f"Модель '{self.model_name}' доступна")
            return True

        except Exception as e:
            logger.error(f"Ошибка проверки доступности модели: {e}")
            return False

    def generate(
        self,
        prompt: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        top_p: Optional[float] = None
    ) -> str:
        """
        Генерация текста через Hugging Face модель.

        Args:
            prompt: Промпт для генерации
            temperature: Температура генерации
            max_tokens: Максимальное количество токенов
            top_p: Top-p параметр

        Returns:
            Сгенерированный текст

        Raises:
            ValueError: При ошибке генерации
        """
        temperature = temperature or settings.temperature
        max_tokens = max_tokens or settings.max_tokens
        top_p = top_p or settings.top_p

        # Загрузка модели, если еще не загружена
        if not self._model_loaded:
            self._load_model()

        if self.generator is None:
            raise ValueError("Модель не загружена")

        try:
            logger.debug(f"Генерация текста: модель={self.model_name}, temperature={temperature}, max_tokens={max_tokens}")

            # Для инструктивных моделей может потребоваться специальный формат
            # Проверяем, является ли модель инструктивной
            is_instruct_model = "instruct" in self.model_name.lower() or "chat" in self.model_name.lower()
            
            # Форматирование промпта для инструктивных моделей
            if is_instruct_model and hasattr(self.tokenizer, "apply_chat_template"):
                # Используем формат чата для инструктивных моделей
                messages = [{"role": "user", "content": prompt}]
                formatted_prompt = self.tokenizer.apply_chat_template(
                    messages, 
                    tokenize=False, 
                    add_generation_prompt=True
                )
            else:
                formatted_prompt = prompt

            # Генерация текста
            results = self.generator(
                formatted_prompt,
                max_new_tokens=max_tokens,
                temperature=temperature,
                top_p=top_p,
                do_sample=True,
                num_return_sequences=1,
                pad_token_id=self.tokenizer.eos_token_id,
                eos_token_id=self.tokenizer.eos_token_id,
                return_full_text=False
            )

            # Извлечение сгенерированного текста
            if not results or len(results) == 0:
                raise ValueError("Пустой ответ от модели")

            generated_text = results[0].get("generated_text", "").strip()

            if not generated_text:
                raise ValueError("Пустой ответ от модели")

            logger.debug(f"Получен ответ длиной {len(generated_text)} символов")
            return generated_text

        except Exception as e:
            logger.error(f"Ошибка генерации текста: {e}", exc_info=True)
            raise ValueError(f"Ошибка генерации: {e}")

