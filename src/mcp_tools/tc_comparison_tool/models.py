"""
Pydantic модели для TC Comparison Tool.
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum


class RequirementCategory(str, Enum):
    """Категории требований."""
    ELECTRICAL = "electrical"       # Электрическая часть
    CIVIL = "civil"                 # Строительная часть
    AUTOMATION = "automation"       # АСУ ТП, релейная защита
    SAFETY = "safety"               # Охрана труда, пожарная безопасность
    OTHER = "other"                 # Прочее


class Requirement(BaseModel):
    """Отдельное требование из документа."""
    
    id: str = Field(..., description="Номер пункта (например, '1.2' или '3.1.4')")
    text: str = Field(..., description="Текст требования")
    category: RequirementCategory = Field(default=RequirementCategory.OTHER, description="Категория")
    source: str = Field(default="unknown", description="Источник (assignment или tu)")


class MissingRequirement(BaseModel):
    """Требование из ТУ, отсутствующее в Задании."""
    
    tu_requirement: Requirement = Field(..., description="Оригинальное требование из ТУ")
    reason: str = Field(..., description="Почему оно считается отсутствующим")
    criticality: str = Field(default="medium", description="Критичность: high, medium, low")


class Conflict(BaseModel):
    """Противоречие между Заданием и ТУ."""
    
    tu_requirement: Requirement = Field(..., description="Требование из ТУ")
    assignment_requirement: Requirement = Field(..., description="Соответствующий пункт из Задания")
    description: str = Field(..., description="Описание противоречия")


class ComparisonReport(BaseModel):
    """Полный отчёт о сверке документов."""
    
    assignment_name: str = Field(..., description="Название Задания на проектирование")
    tu_name: str = Field(..., description="Название ТУ")
    checked_at: str = Field(..., description="Время проверки")
    
    # Статистика
    total_tu_requirements: int = Field(..., description="Всего требований в ТУ")
    total_assignment_requirements: int = Field(..., description="Всего требований в Задании")
    matched_count: int = Field(..., description="Совпавших требований")
    
    # Результаты
    missing_in_assignment: List[MissingRequirement] = Field(
        ..., description="Требования ТУ, не отражённые в Задании"
    )
    conflicts: List[Conflict] = Field(..., description="Найденные противоречия")
    
    @property
    def has_issues(self) -> bool:
        """Есть ли проблемы (пропуски или конфликты)."""
        return len(self.missing_in_assignment) > 0 or len(self.conflicts) > 0