"""
Унифицированный клиент для работы с LLM.

Поддерживает провайдеры:
- openai (GPT-4o, GPT-4o-mini)
- anthropic (Claude 3.5 Sonnet)
- local (Ollama, vLLM через OpenAI-совместимый API)

Использование:
    from src.agent.llm_client import LLMClient

    client = LLMClient()
    response = client.chat([{"role": "user", "content": "Привет"}])
    
    # Для получения JSON-ответа (удобно для MCP tools)
    data = client.chat_json([{"role": "user", "content": "Дай список в JSON"}])
"""

import json
from typing import Any
from openrouter import OpenRouter
from openai import OpenAI
from anthropic import Anthropic
import os

from src.config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


class LLMClient:
    """
    Обёртка над SDK провайдеров LLM.
    """

    def __init__(
        self,
        provider: str | None = None,
        model: str | None = None,
        temperature: float | None = None,
    ):
        """
        Args:
            provider: 'openai', 'anthropic', 'local'. По умолчанию из settings.
            model: Название модели. По умолчанию из settings.
            temperature: Температура генерации.
        """
        self.provider = provider or settings.llm.provider
        self.model = model or settings.llm.model
        self.temperature = temperature if temperature is not None else settings.llm.temperature
        self.max_tokens = settings.llm.max_tokens

        self._init_client()

    def _init_client(self):
        """Инициализирует нужный SDK клиент."""
        # Нормализуем название провайдера
        provider_lower = self.provider.lower()
        
        # Все OpenAI-совместимые провайдеры (OpenAI, Ollama, LM Studio, OpenRouter, vLLM)
        openai_compatible = ("openai", "local", "openrouter", "ollama", "lmstudio", "vllm")
        
        if provider_lower in openai_compatible:
            # Получаем API ключ из нужного места
            if provider_lower == "openrouter":
                api_key = settings.llm.api_key or os.getenv("OPENROUTER_API_KEY")
                if not api_key:
                    raise ValueError("Для OpenRouter необходим OPENROUTER_API_KEY в .env")
            elif provider_lower == "ollama":
                # Ollama не требует API ключ, но OpenAI SDK требует хотя бы какую-то строку
                api_key = "ollama"
            else:
                api_key = settings.llm.api_key or "not-needed"
            
            base_url = settings.llm.base_url
            
            # Автоматически подставляем дефолтные URL, если не указаны
            if not base_url:
                defaults = {
                    "ollama": "http://localhost:11434/v1",
                    "lmstudio": "http://localhost:1234/v1",
                    "vllm": "http://localhost:8000/v1",
                }
                base_url = defaults.get(provider_lower, "http://localhost:11434/v1")
            
            # Автоматически добавляем /v1, если его нет
            if not base_url.rstrip('/').endswith('/v1'):
                base_url = base_url.rstrip('/') + '/v1'
            
            self.client = OpenAI(api_key=api_key, base_url=base_url)
            logger.info(
                "LLM клиент инициализирован",
                provider=self.provider,
                model=self.model,
                base_url=base_url,
            )
        
        elif provider_lower == "anthropic":
            api_key = settings.llm.api_key
            if not api_key:
                raise ValueError("Для Anthropic необходим ANTHROPIC_API_KEY в .env")
                
            self.client = Anthropic(api_key=api_key)
            logger.info("LLM клиент инициализирован", provider=self.provider, model=self.model)
        else:
            raise ValueError(f"Неизвестный провайдер LLM: {self.provider}")

    def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float | None = None,
        max_tokens: int | None = None,
        system_prompt: str | None = None,
    ) -> str:
        """
        Отправляет запрос к LLM и возвращает текстовый ответ.

        Args:
            messages: Список словарей [{"role": "user", "content": "..."}]
            temperature: Переопределение температуры
            max_tokens: Переопределение лимита токенов
            system_prompt: Системный промпт (добавляется первым сообщением)

        Returns:
            Строка с ответом модели
        """
        temp = temperature if temperature is not None else self.temperature
        tokens = max_tokens or self.max_tokens

        # Формируем финальный список сообщений
        final_messages = []
        if system_prompt:
            final_messages.append({"role": "system", "content": system_prompt})
        final_messages.extend(messages)

        logger.debug(
            "Запрос к LLM",
            provider=self.provider,
            model=self.model,
            messages_count=len(final_messages),
        )

        try:
            if self.provider.lower() in ("openai", "local", "openrouter", "ollama", "lmstudio", "vllm"):
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=final_messages,
                    temperature=temp,
                    max_tokens=tokens,
                )
                return response.choices[0].message.content.strip()
            
            elif self.provider.lower() == "anthropic":
                # ... (без изменений)       
                # У Anthropic system промпт передаётся отдельным параметром
                sys_prompt = None
                user_messages = final_messages
                if final_messages and final_messages[0]["role"] == "system":
                    sys_prompt = final_messages[0]["content"]
                    user_messages = final_messages[1:]

                response = self.client.messages.create(
                    model=self.model,
                    max_tokens=tokens,
                    system=sys_prompt or "Ты полезный ассистент.",
                    messages=user_messages,
                )
                return response.content[0].text.strip()

        except Exception as e:
            logger.error("Ошибка запроса к LLM", provider=self.provider, error=str(e))
            raise

    def chat_json(
        self,
        messages: list[dict[str, str]],
        system_prompt: str | None = None,
        temperature: float = 0.1,  # Для JSON лучше низкая температура
    ) -> Any:
        """
        Отправляет запрос и парсит ответ как JSON.
        Идеально для MCP tools, которые возвращают структурированные данные.

        Returns:
            Распарсенный объект (dict или list)
        """
        # Добавляем инструкцию в системный промпт
        json_instruction = "Отвечай СТРОГО валидным JSON. Не используй markdown-разметку ```json ... ```."
        full_system = f"{system_prompt or ''}\n\n{json_instruction}".strip()

        raw_response = self.chat(
            messages=messages,
            system_prompt=full_system,
            temperature=temperature,
        )

        # Очистка от возможной markdown-разметки (если модель всё же её добавила)
        cleaned_response = raw_response
        if cleaned_response.startswith("```json"):
            cleaned_response = cleaned_response[7:]
        if cleaned_response.startswith("```"):
            cleaned_response = cleaned_response[3:]
        if cleaned_response.endswith("```"):
            cleaned_response = cleaned_response[:-3]
        cleaned_response = cleaned_response.strip()

        try:
            return json.loads(cleaned_response)
        except json.JSONDecodeError as e:
            logger.error(
                "LLM вернул невалидный JSON",
                raw_response=raw_response[:200],
                error=str(e),
            )
            # Возвращаем сырой текст, чтобы вызывающий код мог решить, что делать
            return {"error": "invalid_json", "raw": raw_response}