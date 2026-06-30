"""
Pydantic модели для GOST Validator Tool.
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import date
from enum import Enum


class GOSTStatus(str, Enum):
    """Статус нормативного документа."""
    
    ACTIVE = "active"           # Действующий
    REPLACED = "replaced"       # Заменён новым
    CANCELLED = "cancelled"     # Отменён без замены
    UNKNOWN = "unknown"         # Не найден в базе


class GOSTReference(BaseModel):
    """Информация о нормативном документе."""
    
    number: str = Field(..., description="Номер документа (например, ГОСТ Р 50571.5.52-2011)")
    name: Optional[str] = Field(None, description="Название документа")
    status: GOSTStatus = Field(..., description="Текущий статус")
    replacement: Optional[str] = Field(
        None, 
        description="Номер заменяющего документа (если status=replaced)"
    )
    valid_from: Optional[date] = Field(None, description="Дата введения в действие")
    valid_until: Optional[date] = Field(None, description="Дата окончания действия")
    comment: Optional[str] = Field(None, description="Комментарий о статусе")


class GOSTExtractionResult(BaseModel):
    """Результат извлечения ссылок на ГОСТ из текста."""
    
    references: List[GOSTReference] = Field(..., description="Найденные ссылки")
    total_count: int = Field(..., description="Общее количество ссылок")
    source_text_length: int = Field(..., description="Длина исходного текста")


class GOSTValidationReport(BaseModel):
    """Полный отчёт о проверке актуальности ГОСТ."""
    
    document_name: str = Field(..., description="Название проверенного документа")
    checked_at: str = Field(..., description="Время проверки")
    
    total_references: int = Field(..., description="Всего ссылок найдено")
    active_count: int = Field(..., description="Действующих")
    replaced_count: int = Field(..., description="Заменённых")
    cancelled_count: int = Field(..., description="Отменённых")
    unknown_count: int = Field(..., description="Не найденных в базе")
    
    references: List[GOSTReference] = Field(..., description="Детальная информация по каждой ссылке")
    recommendations: List[str] = Field(..., description="Рекомендации по замене устаревших")
    
    @property
    def has_outdated(self) -> bool:
        """Есть ли устаревшие ссылки."""
        return self.replaced_count > 0 or self.cancelled_count > 0