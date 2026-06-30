"""
Tech Solutions Search Tool — MCP tool для поиска технических решений.

Task 4 из MVP: Поиск в проектной документации, схеме выдачи мощности
технических решений, соответствующих конкретным пунктам задания на
проектирование, технических условий, с формированием отчёта в виде
таблицы и перекрёстных ссылок.
"""

from mcp.server.fastmcp import FastMCP

from src.mcp_tools.base_tool import BaseMCPTool
from src.mcp_tools.tech_solutions_search_tool.search_engine import TechSolutionsSearchEngine
from src.mcp_tools.tech_solutions_search_tool.report_generator import ReportGenerator

# Создаём MCP сервер для этого tool
mcp = FastMCP("Tech Solutions Search Tool")


class TechSolutionsSearchTool(BaseMCPTool):
    """
    Tool для поиска технических решений в документации.
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.search_engine = TechSolutionsSearchEngine(
            rag_pipeline=self.rag_pipeline,
            llm_client=self.llm_client,
        )
        self.report_generator = ReportGenerator()

    async def execute(
        self,
        assignment_text: str,
        tu_text: str | None = None,
        assignment_name: str = "Задание на проектирование",
        tu_name: str = "Технические условия",
    ) -> dict:
        """
        Ищет технические решения в документации по требованиям Задания и ТУ.

        Args:
            assignment_text: Текст Задания на проектирование
            tu_text: Текст ТУ (опционально)
            assignment_name: Название Задания
            tu_name: Название ТУ

        Returns:
            Словарь с отчётом и таблицей перекрёстных ссылок
        """
        try:
            self.logger.info(
                "Начало поиска технических решений",
                assignment_len=len(assignment_text),
                tu_len=len(tu_text) if tu_text else 0,
            )
            
            # Валидация
            if not assignment_text.strip():
                raise ValueError("Текст Задания на проектирование пуст")
            
            # Проверяем, есть ли данные в RAG
            stats = self.rag_pipeline.get_stats()
            if stats["count"] == 0:
                self.logger.warning("RAG коллекция пуста. Сначала загрузите проектную документацию.")
                return {
                    "status": "warning",
                    "message": "База знаний пуста. Загрузите проектную документацию через Ingestion Pipeline.",
                    "report": None,
                }
            
            # Шаг 1: Поиск решений
            self.logger.info("Шаг 1: Поиск решений для требований...")
            solutions_data = self.search_engine.search_all_solutions(
                assignment_text=assignment_text,
                tu_text=tu_text,
                n_results_per_req=5,
            )
            
            if not solutions_data:
                self.logger.warning("Решения не найдены")
                return {
                    "status": "warning",
                    "message": "Не удалось найти технические решения. Проверьте, что документация загружена в RAG.",
                    "report": None,
                }
            
            # Шаг 2: Генерация отчёта
            self.logger.info("Шаг 2: Генерация отчёта...")
            report = self.report_generator.generate_report(
                solutions_data=solutions_data,
                assignment_name=assignment_name,
                tu_name=tu_name,
            )
            
            # Шаг 3: Генерация резюме
            summary = self.report_generator.generate_summary(report)
            
            self.logger.info(
                "Поиск завершён",
                total=report.total_requirements,
                implemented=report.implemented_count,
                coverage=report.coverage_percentage,
            )
            
            return {
                "status": "success",
                "report": report.dict(),
                "summary": summary,
            }

        except Exception as e:
            return self.handle_error(e, context="Поиск технических решений")


# Регистрируем tools в MCP
@mcp.tool()
async def search_technical_solutions(
    assignment_text: str,
    tu_text: str | None = None,
    assignment_name: str = "Задание на проектирование",
    tu_name: str = "Технические условия",
) -> dict:
    """
    Ищет технические решения в проектной документации по требованиям Задания и ТУ.
    Формирует отчёт в виде таблицы перекрёстных ссылок.
    
    Args:
        assignment_text: Текст Задания на проектирование
        tu_text: Текст ТУ (опционально)
        assignment_name: Название Задания
        tu_name: Название ТУ
    
    Returns:
        Отчёт с таблицей перекрёстных ссылок и резюме
    """
    tool = TechSolutionsSearchTool()
    return await tool.execute(
        assignment_text=assignment_text,
        tu_text=tu_text,
        assignment_name=assignment_name,
        tu_name=tu_name,
    )