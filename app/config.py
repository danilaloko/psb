"""Управление конфигурацией приложения."""

from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Настройки приложения."""

    # Ollama настройки
    ollama_host: str = Field(
        default="http://ollama:11434",
        description="Адрес Ollama сервиса"
    )
    model_name: str = Field(
        default="llama2",
        description="Название модели в Ollama"
    )
    ollama_timeout: int = Field(
        default=30,
        description="Таймаут запросов к Ollama в секундах"
    )

    # Сервер настройки
    server_host: str = Field(
        default="0.0.0.0",
        description="Хост для запуска сервера"
    )
    server_port: int = Field(
        default=8000,
        description="Порт для запуска сервера"
    )

    # Параметры генерации
    temperature: float = Field(
        default=0.4,
        ge=0.0,
        le=1.0,
        description="Температура генерации (0.0-1.0)"
    )
    max_tokens: int = Field(
        default=1500,
        ge=1,
        description="Максимальное количество токенов"
    )
    top_p: float = Field(
        default=0.9,
        ge=0.0,
        le=1.0,
        description="Top-p параметр генерации"
    )

    # Логирование
    log_level: str = Field(
        default="INFO",
        description="Уровень логирования"
    )

    # Пути
    config_path: Path = Field(
        default=Path("config"),
        description="Путь к директории с конфигурацией"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        env_prefix="",
        extra="ignore"
    )

    @property
    def prompts_config_path(self) -> Path:
        """Путь к файлу с шаблонами промптов."""
        return self.config_path / "prompts.yaml"


# Глобальный экземпляр настроек
settings = Settings()

