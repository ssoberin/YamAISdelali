"""
Базовый класс для всех MCP tools.

Предоставляет общую инфраструктуру:
- Инициализация RAG pipeline
- Инициализация LLM клиента
- Обработка ошибок
- Логирование

Все MCP tools наследуются от этого класса.
"""

from abc import ABC
from typing import Optional

from src.rag.rag_pipeline import RAGPipeline
from src.agent.llm_client import LLMClient
from src.utils.logger import get_logger


class BaseMCPTool(ABC):
    """
    Базовый класс для MCP tools.
    
    Наследники должны реализовать метод execute().
    """

    def __init__(
        self,
        collection_name: str = "default",
        llm_client: Optional[LLMClient] = None,
        rag_pipeline: Optional[RAGPipeline] = None,
    ):
        """
        Args:
            collection_name: Название коллекции в RAG
            llm_client: Клиент LLM (если None, создаётся автоматически)
            rag_pipeline: RAG pipeline (если None, создаётся автоматически)
        """
        self.collection_name = collection_name
        self.logger = get_logger(self.__class__.__name__)
        
        # Инициализация компонентов
        self.llm_client = llm_client or LLMClient()
        self.rag_pipeline = rag_pipeline or RAGPipeline(
            collection_name=collection_name,
            llm_client=self.llm_client,
        )
        
        self.logger.info(
            "MCP Tool инициализирован",
            tool=self.__class__.__name__,
            collection=collection_name,
        )

    async def execute(self, **kwargs) -> dict:
        """
        Основной метод выполнения tool.
        
        Должен быть переопределён в наследниках.
        
        Returns:
            Словарь с результатами выполнения
        """
        raise NotImplementedError("Метод execute() должен быть реализован в наследнике")

    def handle_error(self, error: Exception, context: str = "") -> dict:
        """
        Стандартизированная обработка ошибок.
        
        Args:
            error: Исключение
            context: Дополнительный контекст
            
        Returns:
            Словарь с информацией об ошибке
        """
        error_msg = str(error)
        self.logger.error(
            "Ошибка выполнения tool",
            tool=self.__class__.__name__,
            context=context,
            error=error_msg,
        )
        
        return {
            "status": "error",
            "error": error_msg,
            "context": context,
        }