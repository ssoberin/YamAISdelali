"""
TC Comparison Tool — MCP tool для сверки Задания на проектирование с ТУ.

Task 3 из MVP: Автоматическая сверка задания на проектирование 
с техническими условиями.
"""

from mcp.server.fastmcp import FastMCP

from src.mcp_tools.base_tool import BaseMCPTool
from src.mcp_tools.tc_comparison_tool.requirement_extractor import RequirementExtractor
from src.mcp_tools.tc_comparison_tool.comparator import TCComparator

# Создаём MCP сервер для этого tool
mcp = FastMCP("TC Comparison Tool")


class TCComparisonTool(BaseMCPTool):
    """
    Tool для сверки Задания на проектирование и ТУ.
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.extractor = RequirementExtractor(llm_client=self.llm_client)
        self.comparator = TCComparator(llm_client=self.llm_client)

    async def execute(
        self,
        assignment_text: str,
        tu_text: str,
        assignment_name: str = "Задание на проектирование",
        tu_name: str = "Технические условия",
    ) -> dict:
        """
        Сравнивает Задание на проектирование с ТУ.

        Args:
            assignment_text: Текст Задания на проектирование
            tu_text: Текст Технических условий
            assignment_name: Название Задания
            tu_name: Название ТУ

        Returns:
            Словарь с отчётом о сверке
        """
        try:
            self.logger.info(
                "Начало сверки документов",
                assignment_len=len(assignment_text),
                tu_len=len(tu_text),
            )
            
            # Валидация
            if not assignment_text.strip() or not tu_text.strip():
                raise ValueError("Текст одного из документов пуст")
            
            # Шаг 1: Извлечение требований
            self.logger.info("Шаг 1: Извлечение требований из Задания...")
            assignment_reqs = self.extractor.extract(
                assignment_text, source="assignment", document_name=assignment_name
            )
            
            self.logger.info("Шаг 2: Извлечение требований из ТУ...")
            tu_reqs = self.extractor.extract(
                tu_text, source="tu", document_name=tu_name
            )
            
            if not tu_reqs:
                self.logger.warning("Не удалось извлечь требования из ТУ")
                return {
                    "status": "warning",
                    "message": "Не удалось извлечь требования из ТУ. Проверьте формат текста.",
                    "report": None,
                }
            
            # Шаг 2: Сравнение
            self.logger.info("Шаг 3: Сравнение требований...")
            report = self.comparator.compare(
                assignment_requirements=assignment_reqs,
                tu_requirements=tu_reqs,
                assignment_name=assignment_name,
                tu_name=tu_name,
            )
            
            self.logger.info(
                "Сверка завершена",
                missing=len(report.missing_in_assignment),
                conflicts=len(report.conflicts),
            )
            
            return {
                "status": "success",
                "report": report.dict(),
            }

        except Exception as e:
            return self.handle_error(e, context="Сверка Задания и ТУ")


# Регистрируем tools в MCP
@mcp.tool()
async def compare_assignment_with_tu(
    assignment_text: str,
    tu_text: str,
    assignment_name: str = "Задание на проектирование",
    tu_name: str = "Технические условия",
) -> dict:
    """
    Сравнивает Задание на проектирование с Техническими условиями.
    Находит пропущенные требования и противоречия.
    
    Args:
        assignment_text: Текст Задания на проектирование
        tu_text: Текст ТУ
        assignment_name: Название Задания
        tu_name: Название ТУ
    
    Returns:
        Отчёт о сверке с таблицей расхождений
    """
    tool = TCComparisonTool()
    return await tool.execute(
        assignment_text=assignment_text,
        tu_text=tu_text,
        assignment_name=assignment_name,
        tu_name=tu_name,
    )