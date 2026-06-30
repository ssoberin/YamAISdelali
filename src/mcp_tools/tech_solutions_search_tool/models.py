"""
Pydantic модели для Tech Solutions Search Tool.
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class TechnicalSolution(BaseModel):
    """Найденное техническое решение."""
    
    requirement_id: str = Field(..., description="ID требования из Задания/ТУ")
    requirement_text: str = Field(..., description="Текст требования")
    
    is_implemented: bool = Field(..., description="Реализовано ли решение")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Уверенность (0-1)")
    
    quote: Optional[str] = Field(None, description="Цитата из документации")
    location: Optional[str] = Field(None, description="Место в документации (раздел, страница)")
    document_source: Optional[str] = Field(None, description="Источник (имя файла)")
    
    comment: Optional[str] = Field(None, description="Комментарий инженера")


class SearchReport(BaseModel):
    """Полный отчёт о поиске технических решений."""
    
    assignment_name: str = Field(..., description="Название Задания")
    tu_name: str = Field(..., description="Название ТУ")
    searched_at: str = Field(..., description="Время поиска")
    
    # Статистика
    total_requirements: int = Field(..., description="Всего требований")
    implemented_count: int = Field(..., description="Найдено реализаций")
    not_found_count: int = Field(..., description="Не найдено")
    average_confidence: float = Field(..., description="Средняя уверенность")
    
    # Результаты
    solutions: List[TechnicalSolution] = Field(..., description="Найденные решения")
    
    # Таблица перекрёстных ссылок (для UI)
    cross_reference_table: str = Field(
        default="",
        description="Markdown-таблица перекрёстных ссылок"
    )
    
    @property
    def coverage_percentage(self) -> float:
        """Процент покрытия требований."""
        if self.total_requirements == 0:
            return 0.0
        return (self.implemented_count / self.total_requirements) * 100