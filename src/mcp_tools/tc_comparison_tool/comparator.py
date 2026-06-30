"""
Логика сравнения двух списков требований.
"""

from typing import List
from datetime import datetime

from src.mcp_tools.tc_comparison_tool.models import (
    Requirement,
    ComparisonReport,
    MissingRequirement,
    Conflict,
)
from src.agent.llm_client import LLMClient
from src.agent.prompt_templates import Prompts
from src.utils.logger import get_logger

logger = get_logger(__name__)


class TCComparator:
    """
    Сравнивает требования Задания на проектирование и ТУ.
    """

    def __init__(self, llm_client: LLMClient | None = None):
        self.llm_client = llm_client or LLMClient()

    def compare(
        self,
        assignment_requirements: List[Requirement],
        tu_requirements: List[Requirement],
        assignment_name: str = "Задание",
        tu_name: str = "ТУ",
    ) -> ComparisonReport:
        """
        Сравнивает два списка требований.

        Args:
            assignment_requirements: Требования из Задания
            tu_requirements: Требования из ТУ
            assignment_name: Название Задания
            tu_name: Название ТУ

        Returns:
            ComparisonReport
        """
        logger.info(
            "Начало сравнения",
            assignment_count=len(assignment_requirements),
            tu_count=len(tu_requirements),
        )

        if not tu_requirements:
            logger.warning("Список требований ТУ пуст")
            return self._empty_report(assignment_name, tu_name, len(assignment_requirements), 0)

        # Формируем текстовое представление для LLM
        assignment_text = self._format_requirements(assignment_requirements)
        tu_text = self._format_requirements(tu_requirements)

        try:
            prompt = Prompts.TU_COMPARISON.format(
                assignment_text=assignment_text,
                tu_text=tu_text,
            )
            
            response = self.llm_client.chat_json(
                messages=[{"role": "user", "content": prompt}],
                system_prompt=Prompts.SYSTEM_PROMPT,
            )
            
            # Парсим ответ
            missing_raw = response.get("missing_in_assignment", [])
            conflicts_raw = response.get("conflicts", [])
            
            missing = [MissingRequirement(**m) for m in missing_raw if isinstance(m, dict)]
            conflicts = [Conflict(**c) for c in conflicts_raw if isinstance(c, dict)]
            
            # Подсчёт совпадений (упрощённо)
            matched = len(tu_requirements) - len(missing)
            if matched < 0:
                matched = 0

            report = ComparisonReport(
                assignment_name=assignment_name,
                tu_name=tu_name,
                checked_at=datetime.now().isoformat(),
                total_tu_requirements=len(tu_requirements),
                total_assignment_requirements=len(assignment_requirements),
                matched_count=matched,
                missing_in_assignment=missing,
                conflicts=conflicts,
            )
            
            logger.info(
                "Сравнение завершено",
                missing=len(missing),
                conflicts=len(conflicts),
            )
            
            return report

        except Exception as e:
            logger.error("Ошибка сравнения", error=str(e))
            # Возвращаем пустой отчёт с ошибкой в виде конфликта
            return ComparisonReport(
                assignment_name=assignment_name,
                tu_name=tu_name,
                checked_at=datetime.now().isoformat(),
                total_tu_requirements=len(tu_requirements),
                total_assignment_requirements=len(assignment_requirements),
                matched_count=0,
                missing_in_assignment=[],
                conflicts=[
                    Conflict(
                        tu_requirement=tu_requirements[0] if tu_requirements else Requirement(id="0", text="Ошибка"),
                        assignment_requirement=Requirement(id="0", text="Ошибка"),
                        description=f"Не удалось выполнить сравнение: {str(e)}",
                    )
                ],
            )

    def _format_requirements(self, requirements: List[Requirement]) -> str:
        """Форматирует список требований в текст для промпта."""
        lines = []
        for req in requirements:
            lines.append(f"[{req.id}] ({req.category.value}) {req.text}")
        return "\n".join(lines)

    def _empty_report(
        self, 
        assignment_name: str, 
        tu_name: str, 
        assign_count: int, 
        tu_count: int
    ) -> ComparisonReport:
        return ComparisonReport(
            assignment_name=assignment_name,
            tu_name=tu_name,
            checked_at=datetime.now().isoformat(),
            total_tu_requirements=tu_count,
            total_assignment_requirements=assign_count,
            matched_count=0,
            missing_in_assignment=[],
            conflicts=[],
        )