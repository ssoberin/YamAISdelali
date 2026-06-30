"""
Оркестратор агента — управляет всеми MCP tools.

Определяет, какой tool вызвать, маршрутизирует запросы,
обрабатывает цепочки вызовов и форматирует результаты.

Использование:
    from src.agent.orchestrator import AgentOrchestrator

    orchestrator = AgentOrchestrator()
    
    # Выполнить одну задачу
    result = orchestrator.execute_task(
        task_type="gost_validation",
        document_text=text,
        document_name="Задание.pdf"
    )
    
    # Выполнить полный workflow
    result = orchestrator.run_full_workflow(
        scanned_files=["scan.pdf"],
        assignment_text="...",
        tu_text="...",
        project_docs=["проект.pdf"]
    )
"""

from enum import Enum
from typing import Dict, Any, List, Optional
from datetime import datetime

from src.utils.logger import get_logger
from src.agent.llm_client import LLMClient
from src.rag.rag_pipeline import RAGPipeline
from src.ingestion.pipeline import IngestionPipeline

logger = get_logger(__name__)


class TaskType(str, Enum):
    """Типы задач, которые может выполнять агент."""
    
    OCR = "ocr"                           # Task 1: Распознавание текста
    GOST_VALIDATION = "gost_validation"   # Task 2: Проверка ГОСТ
    TC_COMPARISON = "tc_comparison"       # Task 3: Сверка с ТУ
    TECH_SOLUTIONS_SEARCH = "tech_solutions_search"  # Task 4: Поиск решений
    FULL_WORKFLOW = "full_workflow"       # Полный workflow


class AgentOrchestrator:
    """
    Оркестратор агента — координирует работу всех MCP tools.
    """

    def __init__(
        self,
        llm_client: Optional[LLMClient] = None,
        rag_pipeline: Optional[RAGPipeline] = None,
        ingestion_pipeline: Optional[IngestionPipeline] = None,
    ):
        """
        Args:
            llm_client: Клиент LLM
            rag_pipeline: RAG пайплайн
            ingestion_pipeline: Пайплайн загрузки документов
        """
        self.llm_client = llm_client or LLMClient()
        self.rag_pipeline = rag_pipeline or RAGPipeline(
            collection_name="default",
            llm_client=self.llm_client,
        )
        self.ingestion_pipeline = ingestion_pipeline or IngestionPipeline(
            collection_name="default",
            rag_pipeline=self.rag_pipeline,
        )
        
        # Инициализация tools (ленивая — при первом вызове)
        self._ocr_tool = None
        self._gost_tool = None
        self._tc_tool = None
        self._tech_search_tool = None
        
        logger.info("Agent Orchestrator инициализирован")

    def _get_ocr_tool(self):
        """Ленивая инициализация OCR tool."""
        if self._ocr_tool is None:
            from src.mcp_tools.ocr_tool.tool import OCRTool
            self._ocr_tool = OCRTool(
                llm_client=self.llm_client,
                rag_pipeline=self.rag_pipeline,
            )
        return self._ocr_tool

    def _get_gost_tool(self):
        """Ленивая инициализация GOST Validator tool."""
        if self._gost_tool is None:
            from src.mcp_tools.gost_validator_tool.tool import GOSTValidatorTool
            self._gost_tool = GOSTValidatorTool(
                llm_client=self.llm_client,
                rag_pipeline=self.rag_pipeline,
            )
        return self._gost_tool

    def _get_tc_tool(self):
        """Ленивая инициализация TC Comparison tool."""
        if self._tc_tool is None:
            from src.mcp_tools.tc_comparison_tool.tool import TCComparisonTool
            self._tc_tool = TCComparisonTool(
                llm_client=self.llm_client,
                rag_pipeline=self.rag_pipeline,
            )
        return self._tc_tool

    def _get_tech_search_tool(self):
        """Ленивая инициализация Tech Solutions Search tool."""
        if self._tech_search_tool is None:
            from src.mcp_tools.tech_solutions_search_tool.tool import TechSolutionsSearchTool
            self._tech_search_tool = TechSolutionsSearchTool(
                llm_client=self.llm_client,
                rag_pipeline=self.rag_pipeline,
            )
        return self._tech_search_tool

    async def execute_task(
        self,
        task_type: TaskType,
        **kwargs,
    ) -> Dict[str, Any]:
        """
        Выполняет одну задачу через соответствующий tool.

        Args:
            task_type: Тип задачи
            **kwargs: Параметры для tool

        Returns:
            Словарь с результатом выполнения

        Пример:
            result = await orchestrator.execute_task(
                TaskType.GOST_VALIDATION,
                document_text=text,
                document_name="Задание.pdf"
            )
        """
        logger.info(
            "Выполнение задачи",
            task_type=task_type.value,
            kwargs_keys=list(kwargs.keys()),
        )
        
        start_time = datetime.now()
        
        try:
            if task_type == TaskType.OCR:
                result = await self._execute_ocr(**kwargs)
            elif task_type == TaskType.GOST_VALIDATION:
                result = await self._execute_gost_validation(**kwargs)
            elif task_type == TaskType.TC_COMPARISON:
                result = await self._execute_tc_comparison(**kwargs)
            elif task_type == TaskType.TECH_SOLUTIONS_SEARCH:
                result = await self._execute_tech_solutions_search(**kwargs)
            else:
                raise ValueError(f"Неизвестный тип задачи: {task_type}")
            
            # Добавляем метаданные выполнения
            result["execution_time_ms"] = int((datetime.now() - start_time).total_seconds() * 1000)
            result["task_type"] = task_type.value
            
            logger.info(
                "Задача выполнена",
                task_type=task_type.value,
                status=result.get("status"),
                time_ms=result["execution_time_ms"],
            )
            
            return result

        except Exception as e:
            logger.error(
                "Ошибка выполнения задачи",
                task_type=task_type.value,
                error=str(e),
            )
            return {
                "status": "error",
                "error": str(e),
                "task_type": task_type.value,
                "execution_time_ms": int((datetime.now() - start_time).total_seconds() * 1000),
            }

    async def _execute_ocr(self, file_path: str, **kwargs) -> Dict[str, Any]:
        """Выполняет OCR обработку."""
        tool = self._get_ocr_tool()
        return await tool.execute(file_path=file_path, **kwargs)

    async def _execute_gost_validation(
        self,
        document_text: str,
        document_name: str = "unknown",
        **kwargs,
    ) -> Dict[str, Any]:
        """Выполняет проверку ГОСТ."""
        tool = self._get_gost_tool()
        return await tool.execute(
            document_text=document_text,
            document_name=document_name,
        )

    async def _execute_tc_comparison(
        self,
        assignment_text: str,
        tu_text: str,
        assignment_name: str = "Задание",
        tu_name: str = "ТУ",
        **kwargs,
    ) -> Dict[str, Any]:
        """Выполняет сверку с ТУ."""
        tool = self._get_tc_tool()
        return await tool.execute(
            assignment_text=assignment_text,
            tu_text=tu_text,
            assignment_name=assignment_name,
            tu_name=tu_name,
        )

    async def _execute_tech_solutions_search(
        self,
        assignment_text: str,
        tu_text: Optional[str] = None,
        assignment_name: str = "Задание",
        tu_name: str = "ТУ",
        **kwargs,
    ) -> Dict[str, Any]:
        """Выполняет поиск технических решений."""
        tool = self._get_tech_search_tool()
        return await tool.execute(
            assignment_text=assignment_text,
            tu_text=tu_text,
            assignment_name=assignment_name,
            tu_name=tu_name,
        )

    async def run_full_workflow(
        self,
        scanned_files: Optional[List[str]] = None,
        assignment_text: Optional[str] = None,
        tu_text: Optional[str] = None,
        project_docs: Optional[List[str]] = None,
        assignment_name: str = "Задание на проектирование",
        tu_name: str = "Технические условия",
    ) -> Dict[str, Any]:
        """
        Запускает полный workflow обработки документов.

        Последовательность:
        1. OCR сканов (если есть)
        2. Индексация проектной документации в RAG (если есть)
        3. Проверка ГОСТ в Задании
        4. Сверка Задания с ТУ
        5. Поиск технических решений

        Args:
            scanned_files: Список путей к сканам для OCR
            assignment_text: Текст Задания на проектирование
            tu_text: Текст ТУ
            project_docs: Список путей к проектной документации
            assignment_name: Название Задания
            tu_name: Название ТУ

        Returns:
            Словарь с результатами всех этапов
        """
        logger.info("Запуск полного workflow")
        
        start_time = datetime.now()
        results = {
            "workflow_started_at": start_time.isoformat(),
            "stages": {},
        }
        
        # Этап 1: OCR
        if scanned_files:
            logger.info("Этап 1: OCR обработка сканов")
            ocr_results = []
            for file_path in scanned_files:
                result = await self.execute_task(
                    TaskType.OCR,
                    file_path=file_path,
                )
                ocr_results.append(result)
            results["stages"]["ocr"] = ocr_results
        
        # Этап 2: Индексация проектной документации
        if project_docs:
            logger.info("Этап 2: Индексация проектной документации")
            ingestion_results = []
            for doc_path in project_docs:
                from pathlib import Path
                result = self.ingestion_pipeline.process_file(
                    file_path=Path(doc_path),
                    document_type="project_doc",
                )
                ingestion_results.append(result)
            results["stages"]["ingestion"] = ingestion_results
        
        # Этап 3: Проверка ГОСТ
        if assignment_text:
            logger.info("Этап 3: Проверка ГОСТ в Задании")
            gost_result = await self.execute_task(
                TaskType.GOST_VALIDATION,
                document_text=assignment_text,
                document_name=assignment_name,
            )
            results["stages"]["gost_validation"] = gost_result
        
        # Этап 4: Сверка с ТУ
        if assignment_text and tu_text:
            logger.info("Этап 4: Сверка Задания с ТУ")
            tc_result = await self.execute_task(
                TaskType.TC_COMPARISON,
                assignment_text=assignment_text,
                tu_text=tu_text,
                assignment_name=assignment_name,
                tu_name=tu_name,
            )
            results["stages"]["tc_comparison"] = tc_result
        
        # Этап 5: Поиск технических решений
        if assignment_text:
            logger.info("Этап 5: Поиск технических решений")
            tech_result = await self.execute_task(
                TaskType.TECH_SOLUTIONS_SEARCH,
                assignment_text=assignment_text,
                tu_text=tu_text,
                assignment_name=assignment_name,
                tu_name=tu_name,
            )
            results["stages"]["tech_solutions_search"] = tech_result
        
        # Итоговая статистика
        results["workflow_completed_at"] = datetime.now().isoformat()
        results["total_execution_time_ms"] = int(
            (datetime.now() - start_time).total_seconds() * 1000
        )
        results["stages_completed"] = len(results["stages"])
        
        logger.info(
            "Workflow завершён",
            stages=results["stages_completed"],
            total_time_ms=results["total_execution_time_ms"],
        )
        
        return results

    def get_system_status(self) -> Dict[str, Any]:
        """
        Возвращает статус системы: какие компоненты готовы, статистика.

        Returns:
            Словарь со статусом системы
        """
        return {
            "llm_provider": self.llm_client.provider,
            "llm_model": self.llm_client.model,
            "rag_collection": self.rag_pipeline.collection_name,
            "rag_stats": self.rag_pipeline.get_stats(),
            "tools_initialized": {
                "ocr": self._ocr_tool is not None,
                "gost": self._gost_tool is not None,
                "tc": self._tc_tool is not None,
                "tech_search": self._tech_search_tool is not None,
            },
        }