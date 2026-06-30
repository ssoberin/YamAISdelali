"""
Pydantic модели для OCR Tool.
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class OCRPageResult(BaseModel):
    """Результат OCR для одной страницы."""
    
    page_number: int = Field(..., description="Номер страницы")
    text: str = Field(..., description="Распознанный текст")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Уверенность распознавания (0-1)")


class OCRResult(BaseModel):
    """Полный результат OCR обработки документа."""
    
    document_id: str = Field(..., description="ID документа")
    filename: str = Field(..., description="Имя файла")
    total_pages: int = Field(..., description="Количество страниц")
    pages: List[OCRPageResult] = Field(..., description="Результаты по страницам")
    full_text: str = Field(..., description="Полный текст документа")
    average_confidence: float = Field(..., ge=0.0, le=1.0, description="Средняя уверенность")
    processing_time_ms: int = Field(..., description="Время обработки в мс")
    ocr_engine: str = Field(..., description="Использованный OCR движок")
    processed_at: str = Field(
        default_factory=lambda: datetime.now().isoformat(),
        description="Время обработки"
    )
    status: str = Field(default="completed", description="Статус обработки")
    error: Optional[str] = Field(None, description="Ошибка, если была")