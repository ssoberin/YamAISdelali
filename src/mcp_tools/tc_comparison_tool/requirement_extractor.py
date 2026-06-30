"""
Извлечение требований из текстов документов.
"""

from typing import List
from src.mcp_tools.tc_comparison_tool.models import Requirement, RequirementCategory
from src.agent.llm_client import LLMClient
from src.agent.prompt_templates import Prompts
from src.utils.logger import get_logger

logger = get_logger(__name__)


class RequirementExtractor:
    """
    Извлекает структурированные требования из сырого текста.
    """

    def __init__(self, llm_client: LLMClient | None = None):
        self.llm_client = llm_client or LLMClient()

    def extract(
        self,
        text: str,
        source: str = "unknown",
        document_name: str = "unknown",
    ) -> List[Requirement]:
        """
        Извлекает требования из текста.

        Args:
            text: Текст документа
            source: Источник ('assignment' или 'tu')
            document_name: Название документа

        Returns:
            Список объектов Requirement
        """
        logger.info(
            "Извлечение требований",
            source=source,
            document=document_name,
            text_length=len(text),
        )

        try:
            # Ограничиваем текст, чтобы не превысить контекст
            # Для очень больших документов нужно использовать RAG (см. примечание ниже)
            truncated_text = text[:15000] if len(text) > 15000 else text
            
            prompt = Prompts.TU_REQUIREMENT_EXTRACTION.format(text=truncated_text)
            
            response = self.llm_client.chat_json(
                messages=[{"role": "user", "content": prompt}],
                system_prompt=Prompts.SYSTEM_PROMPT,
            )
            
            requirements = []
            if isinstance(response, list):
                for item in response:
                    if isinstance(item, dict):
                        try:
                            # Валидация категории
                            cat = item.get("category", "other")
                            if cat not in [c.value for c in RequirementCategory]:
                                cat = "other"
                                
                            req = Requirement(
                                id=item.get("id", "0.0"),
                                text=item.get("text", ""),
                                category=cat,
                                source=source,
                            )
                            requirements.append(req)
                        except Exception as e:
                            logger.warning("Пропуск невалидного требования", error=str(e))
            
            logger.info("Требования извлечены", count=len(requirements))
            return requirements

        except Exception as e:
            logger.error("Ошибка извлечения требований", error=str(e))
            return []