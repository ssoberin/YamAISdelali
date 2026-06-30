"""
GOST Validator Tool — MCP tool для проверки актуальности ГОСТ и НТД.

Task 2 из MVP: Проверка задания на разработку Схемы выдачи мощности,
задания на проектирование на актуальность ссылок на ГОСТ и НТД.
"""

from mcp.server.fastmcp import FastMCP

from src.mcp_tools.base_tool import BaseMCPTool
from src.mcp_tools.gost_validator_tool.validator import GOSTValidator
from src.mcp_tools.gost_validator_tool.gost_database import GOSTDatabase

# Создаём MCP сервер для этого tool
mcp = FastMCP("GOST Validator Tool")


class GOSTValidatorTool(BaseMCPTool):
    """
    Tool для проверки актуальности ссылок на ГОСТ и НТД.
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.gost_db = GOSTDatabase()
        self.validator = GOSTValidator(
            gost_db=self.gost_db,
            llm_client=self.llm_client,
        )

    async def execute(
        self,
        document_text: str,
        document_name: str = "unknown",
    ) -> dict:
        """
        Проверяет актуальность ссылок на ГОСТ и НТД в документе.

        Args:
            document_text: Текст документа
            document_name: Название документа

        Returns:
            Словарь с отчётом о проверке
        """
        try:
            self.logger.info(
                "Начало проверки ГОСТ",
                document=document_name,
                text_length=len(document_text),
            )
            
            # Валидация
            if not document_text or not document_text.strip():
                raise ValueError("Текст документа пуст")
            
            # Запускаем валидацию
            report = self.validator.validate_document(
                text=document_text,
                document_name=document_name,
            )
            
            self.logger.info(
                "Проверка завершена",
                total=report.total_references,
                has_outdated=report.has_outdated,
            )
            
            return {
                "status": "success",
                "report": report.dict(),
            }

        except Exception as e:
            return self.handle_error(e, context=f"Проверка ГОСТ для {document_name}")


# Регистрируем tools в MCP
@mcp.tool()
async def validate_gost_references(
    document_text: str,
    document_name: str = "unknown",
) -> dict:
    """
    Проверяет актуальность ссылок на ГОСТ и НТД в документе.
    
    Args:
        document_text: Текст документа
        document_name: Название документа
    
    Returns:
        Отчёт с информацией о каждом ГОСТе и рекомендациями
    """
    tool = GOSTValidatorTool()
    return await tool.execute(
        document_text=document_text,
        document_name=document_name,
    )


@mcp.tool()
async def check_specific_gost(gost_number: str) -> dict:
    """
    Проверяет статус конкретного ГОСТа.
    
    Args:
        gost_number: Номер ГОСТ (например, "ГОСТ Р 50571.5.52-2011")
    
    Returns:
        Информация о статусе ГОСТа
    """
    db = GOSTDatabase()
    ref = db.check_status(gost_number)
    
    return {
        "status": "success",
        "reference": ref.dict(),
    }


@mcp.tool()
async def get_replacement_gost(old_gost_number: str) -> dict:
    """
    Находит замену устаревшему ГОСТу.
    
    Args:
        old_gost_number: Номер устаревшего ГОСТа
    
    Returns:
        Информация о заменяющем ГОСТе или None
    """
    db = GOSTDatabase()
    ref = db.get_gost(old_gost_number)
    
    if ref and ref.replacement:
        replacement = db.get_gost(ref.replacement)
        return {
            "status": "success",
            "old_gost": ref.dict(),
            "replacement": replacement.dict() if replacement else None,
        }
    
    return {
        "status": "success",
        "old_gost": ref.dict() if ref else None,
        "replacement": None,
        "message": "Замена не найдена",
    }