"""
OCR Tool — MCP tool для распознавания текста со сканов.

Task 1 из MVP: Поддержка работы с отсканированными документами.
"""

from pathlib import Path
from typing import Optional
from datetime import datetime

from mcp.server.fastmcp import FastMCP

from src.mcp_tools.base_tool import BaseMCPTool
from src.mcp_tools.ocr_tool.models import OCRResult, OCRPageResult
from src.mcp_tools.ocr_tool.ocr_engine import OCREngine
from src.utils.helpers import generate_id

# Создаём MCP сервер для этого tool
mcp = FastMCP("OCR Tool")


class OCRTool(BaseMCPTool):
    """
    Tool для распознавания текста со сканов.
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.ocr_engine = OCREngine()

    async def execute(
        self,
        file_path: str,
        language: str = "rus,eng",
        ocr_engine: str = "tesseract",
    ) -> dict:
        """
        Распознаёт текст из отсканированного документа.

        Args:
            file_path: Путь к PDF/TIFF/JPEG файлу
            language: Языки распознавания через запятую
            ocr_engine: Движок OCR (tesseract/paddleocr)

        Returns:
            Словарь с результатами OCR
        """
        try:
            self.logger.info(
                "Начало OCR обработки",
                file=file_path,
                language=language,
                engine=ocr_engine,
            )
            
            # Валидация пути
            path = Path(file_path)
            if not path.exists():
                raise FileNotFoundError(f"Файл не найден: {file_path}")
            
            # Создаём OCR движок с нужными параметрами
            engine = OCREngine(engine=ocr_engine)
            
            # Определяем тип файла
            ext = path.suffix.lower()
            
            if ext == ".pdf":
                # PDF — распознаём постранично
                page_results = engine.recognize_pdf(path)
            else:
                # Изображение — TODO: реализовать
                self.logger.warning("OCR для изображений пока не реализован")
                page_results = []
            
            # Формируем результат
            full_text = "\n\n".join([p["text"] for p in page_results])
            avg_confidence = sum(p["confidence"] for p in page_results) / len(page_results) if page_results else 0.0
            
            result = OCRResult(
                document_id=generate_id("doc"),
                filename=path.name,
                total_pages=len(page_results),
                pages=[OCRPageResult(**p) for p in page_results],
                full_text=full_text,
                average_confidence=avg_confidence,
                processing_time_ms=0,  # TODO: добавить замер времени
                ocr_engine=ocr_engine,
            )
            
            self.logger.info(
                "OCR завершён",
                pages=result.total_pages,
                confidence=result.average_confidence,
            )
            
            return {
                "status": "success",
                "result": result.dict(),
            }

        except Exception as e:
            return self.handle_error(e, context=f"OCR обработка файла {file_path}")


# Регистрируем tool в MCP
@mcp.tool()
async def extract_text_from_scanned_document(
    file_path: str,
    language: str = "rus,eng",
    ocr_engine: str = "tesseract",
) -> dict:
    """
    Извлекает текст из отсканированного документа (PDF/изображение).
    
    Args:
        file_path: Путь к файлу
        language: Языки распознавания (rus,eng)
        ocr_engine: Движок OCR (tesseract, paddleocr)
    
    Returns:
        Словарь с распознанным текстом и метаданными
    """
    tool = OCRTool()
    return await tool.execute(
        file_path=file_path,
        language=language,
        ocr_engine=ocr_engine,
    )


@mcp.tool()
async def batch_ocr_process(
    file_paths: list[str],
    language: str = "rus,eng",
    ocr_engine: str = "tesseract",
) -> list[dict]:
    """
    Пакетная обработка нескольких документов.
    
    Args:
        file_paths: Список путей к файлам
        language: Языки распознавания
        ocr_engine: Движок OCR
    
    Returns:
        Список результатов OCR
    """
    tool = OCRTool()
    results = []
    
    for file_path in file_paths:
        result = await tool.execute(
            file_path=file_path,
            language=language,
            ocr_engine=ocr_engine,
        )
        results.append(result)
    
    return results