"""
Поисковый движок для технических решений.

Использует RAG для семантического поиска по проектной документации.
"""

from typing import List
from src.rag.rag_pipeline import RAGPipeline
from src.rag.retriever import RetrievalResult
from src.agent.llm_client import LLMClient
from src.agent.prompt_templates import Prompts
from src.mcp_tools.tc_comparison_tool.requirement_extractor import RequirementExtractor
from src.mcp_tools.tc_comparison_tool.models import Requirement
from src.utils.logger import get_logger

logger = get_logger(__name__)


class TechSolutionsSearchEngine:
    """
    Ищет технические решения в документации по требованиям.
    """

    def __init__(
        self,
        rag_pipeline: RAGPipeline,
        llm_client: LLMClient | None = None,
    ):
        """
        Args:
            rag_pipeline: RAG пайплайн с индексированной документацией
            llm_client: Клиент LLM
        """
        self.rag = rag_pipeline
        self.llm_client = llm_client or LLMClient()
        self.requirement_extractor = RequirementExtractor(llm_client=self.llm_client)
        
        logger.info("Tech Solutions Search Engine инициализирован")

    def extract_requirements_from_texts(
        self,
        assignment_text: str,
        tu_text: str | None = None,
    ) -> List[Requirement]:
        """
        Извлекает требования из Задания и ТУ.

        Args:
            assignment_text: Текст Задания на проектирование
            tu_text: Текст ТУ (опционально)

        Returns:
            Объединённый список требований
        """
        logger.info("Извлечение требований из текстов")
        
        requirements = []
        
        # Из Задания
        assignment_reqs = self.requirement_extractor.extract(
            assignment_text, source="assignment", document_name="Задание"
        )
        requirements.extend(assignment_reqs)
        
        # Из ТУ (если есть)
        if tu_text:
            tu_reqs = self.requirement_extractor.extract(
                tu_text, source="tu", document_name="ТУ"
            )
            requirements.extend(tu_reqs)
        
        logger.info("Требования извлечены", total=len(requirements))
        return requirements

    def search_solutions_for_requirement(
        self,
        requirement: Requirement,
        n_results: int = 5,
    ) -> List[RetrievalResult]:
        """
        Ищет релевантные фрагменты документации для одного требования.

        Args:
            requirement: Требование из Задания/ТУ
            n_results: Количество результатов поиска

        Returns:
            Список релевантных фрагментов
        """
        # Формируем поисковый запрос
        query = f"Техническое решение для: {requirement.text}"
        
        # Ищем в RAG
        results = self.rag.search(
            query=query,
            n_results=n_results,
            min_score=0.5,  # Минимальная релевантность
        )
        
        logger.debug(
            "Поиск для требования",
            req_id=requirement.id,
            found=len(results),
        )
        
        return results

    def analyze_implementation(
        self,
        requirement: Requirement,
        search_results: List[RetrievalResult],
    ) -> dict:
        """
        Анализирует, реализовано ли требование в найденных фрагментах.

        Args:
            requirement: Требование
            search_results: Результаты поиска из RAG

        Returns:
            Словарь с анализом:
            {
                "is_implemented": bool,
                "confidence": float,
                "quote": str,
                "location": str,
                "document_source": str,
                "comment": str
            }
        """
        if not search_results:
            return {
                "is_implemented": False,
                "confidence": 1.0,
                "quote": None,
                "location": None,
                "document_source": None,
                "comment": "Релевантные фрагменты не найдены в документации",
            }
        
        # Берём лучший результат
        best_result = search_results[0]
        
        # Формируем промпт для LLM
        prompt = Prompts.TECH_SOLUTION_SEARCH.format(
            requirement=requirement.text,
            doc_chunk=best_result.text,
        )
        
        try:
            response = self.llm_client.chat_json(
                messages=[{"role": "user", "content": prompt}],
                system_prompt=Prompts.SYSTEM_PROMPT,
                temperature=0.1,  # Низкая температура для точности
            )
            
            if isinstance(response, dict):
                return {
                    "is_implemented": response.get("is_implemented", False),
                    "confidence": response.get("confidence", 0.5),
                    "quote": response.get("quote"),
                    "location": response.get("location"),
                    "document_source": best_result.metadata.get("file_name", "unknown"),
                    "comment": response.get("comment"),
                }
            
        except Exception as e:
            logger.error("Ошибка анализа реализации", error=str(e))
        
        # Fallback: если LLM не справился, используем эвристику
        return {
            "is_implemented": best_result.score > 0.7,
            "confidence": best_result.score,
            "quote": best_result.text[:200] + "...",
            "location": f"Фрагмент {best_result.chunk_id}",
            "document_source": best_result.metadata.get("file_name", "unknown"),
            "comment": "Автоматический анализ (LLM недоступен)",
        }

    def search_all_solutions(
        self,
        assignment_text: str,
        tu_text: str | None = None,
        n_results_per_req: int = 5,
    ) -> List[dict]:
        """
        Ищет решения для всех требований.

        Args:
            assignment_text: Текст Задания
            tu_text: Текст ТУ (опционально)
            n_results_per_req: Количество результатов на требование

        Returns:
            Список словарей с результатами анализа
        """
        logger.info("Начало поиска решений для всех требований")
        
        # Извлекаем требования
        requirements = self.extract_requirements_from_texts(
            assignment_text, tu_text
        )
        
        if not requirements:
            logger.warning("Требования не извлечены")
            return []
        
        solutions = []
        
        for i, req in enumerate(requirements, 1):
            logger.info(f"Обработка требования {i}/{len(requirements)}", req_id=req.id)
            
            # Поиск
            search_results = self.search_solutions_for_requirement(
                req, n_results=n_results_per_req
            )
            
            # Анализ
            analysis = self.analyze_implementation(req, search_results)
            
            solutions.append({
                "requirement_id": req.id,
                "requirement_text": req.text,
                **analysis,
            })
        
        logger.info("Поиск завершён", total=len(solutions))
        return solutions