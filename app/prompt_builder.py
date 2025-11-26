"""Построение промптов для разных типов деловых писем."""

import logging
from pathlib import Path
from typing import Dict, Optional

import yaml

from app.config import settings

logger = logging.getLogger(__name__)


class PromptBuilder:
    """Построитель промптов для генерации деловых писем."""

    def __init__(self, prompts_config_path: Optional[Path] = None):
        """
        Инициализация построителя промптов.

        Args:
            prompts_config_path: Путь к файлу с шаблонами промптов
        """
        self.prompts_config_path = prompts_config_path or settings.prompts_config_path
        self.templates: Dict[str, str] = {}
        self._load_templates()

    def _load_templates(self) -> None:
        """Загрузка шаблонов промптов из конфигурационного файла."""
        try:
            if not self.prompts_config_path.exists():
                logger.warning(
                    f"Файл с шаблонами не найден: {self.prompts_config_path}. "
                    "Используются шаблоны по умолчанию."
                )
                self._load_default_templates()
                return

            with open(self.prompts_config_path, "r", encoding="utf-8") as f:
                config = yaml.safe_load(f)

            if not config:
                logger.warning("Файл с шаблонами пуст. Используются шаблоны по умолчанию.")
                self._load_default_templates()
                return

            for letter_type, template_data in config.items():
                if isinstance(template_data, dict):
                    template = template_data.get("template", "")
                else:
                    template = str(template_data)

                if template:
                    self.templates[letter_type] = template
                    logger.debug(f"Загружен шаблон для типа '{letter_type}'")

            if not self.templates:
                logger.warning("Шаблоны не найдены. Используются шаблоны по умолчанию.")
                self._load_default_templates()

        except Exception as e:
            logger.error(f"Ошибка загрузки шаблонов: {e}. Используются шаблоны по умолчанию.")
            self._load_default_templates()

    def _load_default_templates(self) -> None:
        """Загрузка шаблонов по умолчанию."""
        self.templates = {
            "government": """Ты - помощник для составления официальных ответов от банка государственным органам.

Входящее письмо:
{incoming_letter}

Составь официальный ответ в корпоративном стиле банка. Ответ должен быть:
- Формальным и официальным
- Структурированным (приветствие, основная часть, заключение)
- Со ссылками на нормативные акты при необходимости
- Корректным и профессиональным
- Тон: {tone}
- Срочность: {urgency}

Ответ:""",

            "partner": """Ты - помощник для составления деловых писем от банка партнёрам.

Входящее письмо:
{incoming_letter}

Составь деловой ответ в корпоративном стиле банка. Ответ должен быть:
- Деловым и профессиональным
- Сфокусированным на сотрудничестве
- Конструктивным и конкретным
- Структурированным (приветствие, основная часть, заключение)
- Тон: {tone}
- Срочность: {urgency}

Ответ:""",

            "client": """Ты - помощник для составления ответов клиентам банка.

Входящее письмо:
{incoming_letter}

Составь ответ клиенту в корпоративном стиле банка. Ответ должен быть:
- Вежливым и клиентоориентированным
- Понятным и доступным
- Сфокусированным на решении вопроса клиента
- Структурированным (приветствие, основная часть, заключение)
- Тон: {tone}
- Срочность: {urgency}

Ответ:"""
        }
        logger.info("Загружены шаблоны по умолчанию")

    def build_prompt(
        self,
        incoming_letter: str,
        letter_type: str,
        tone: str = "neutral",
        urgency: str = "normal"
    ) -> str:
        """
        Построение промпта для генерации ответа.

        Args:
            incoming_letter: Текст входящего письма
            letter_type: Тип письма (government/partner/client)
            tone: Тон письма (formal/neutral/friendly)
            urgency: Срочность (normal/urgent)

        Returns:
            Готовый промпт для модели

        Raises:
            ValueError: Если тип письма не поддерживается
        """
        if letter_type not in self.templates:
            available_types = ", ".join(self.templates.keys())
            raise ValueError(
                f"Тип письма '{letter_type}' не поддерживается. "
                f"Доступные типы: {available_types}"
            )

        template = self.templates[letter_type]

        # Подстановка переменных
        prompt = template.format(
            incoming_letter=incoming_letter.strip(),
            tone=self._translate_tone(tone),
            urgency=self._translate_urgency(urgency)
        )

        return prompt

    @staticmethod
    def _translate_tone(tone: str) -> str:
        """Перевод тона на русский язык."""
        tone_map = {
            "formal": "формальный",
            "neutral": "нейтральный",
            "friendly": "дружелюбный"
        }
        return tone_map.get(tone.lower(), "нейтральный")

    @staticmethod
    def _translate_urgency(urgency: str) -> str:
        """Перевод срочности на русский язык."""
        urgency_map = {
            "normal": "обычная",
            "urgent": "срочная"
        }
        return urgency_map.get(urgency.lower(), "обычная")


