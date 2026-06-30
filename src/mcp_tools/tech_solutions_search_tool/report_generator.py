"""
Генератор отчётов и таблиц перекрёстных ссылок.
"""

from typing import List
from datetime import datetime

from src.mcp_tools.tech_solutions_search_tool.models import (
    TechnicalSolution,
    SearchReport,
)
from src.utils.logger import get_logger

logger = get_logger(__name__)


class ReportGenerator:
    """
    Генерирует отчёты и таблицы перекрёстных ссылок.
    """

    def generate_report(
        self,
        solutions_data: List[dict],
        assignment_name: str = "Задание",
        tu_name: str = "ТУ",
    ) -> SearchReport:
        """
        Генерирует полный отчёт из списка решений.

        Args:
            solutions_data: Список словарей с результатами поиска
            assignment_name: Название Задания
            tu_name: Название ТУ

        Returns:
            SearchReport
        """
        logger.info("Генерация отчёта", solutions_count=len(solutions_data))
        
        # Преобразуем в объекты TechnicalSolution
        solutions = [TechnicalSolution(**data) for data in solutions_data]
        
        # Статистика
        total = len(solutions)
        implemented = sum(1 for s in solutions if s.is_implemented)
        not_found = total - implemented
        avg_confidence = sum(s.confidence for s in solutions) / total if total > 0 else 0.0
        
        # Генерируем таблицу перекрёстных ссылок
        cross_ref_table = self.generate_cross_reference_table(solutions)
        
        report = SearchReport(
            assignment_name=assignment_name,
            tu_name=tu_name,
            searched_at=datetime.now().isoformat(),
            total_requirements=total,
            implemented_count=implemented,
            not_found_count=not_found,
            average_confidence=avg_confidence,
            solutions=solutions,
            cross_reference_table=cross_ref_table,
        )
        
        logger.info(
            "Отчёт сгенерирован",
            total=total,
            implemented=implemented,
            coverage=report.coverage_percentage,
        )
        
        return report

    def generate_cross_reference_table(
        self,
        solutions: List[TechnicalSolution],
    ) -> str:
        """
        Генерирует Markdown-таблицу перекрёстных ссылок.

        Формат:
        | № | Требование | Реализация | Цитата | Статус |
        
        Args:
            solutions: Список технических решений

        Returns:
            Markdown-таблица
        """
        if not solutions:
            return "Нет данных для таблицы"
        
        lines = []
        lines.append("| № | Требование | Реализация | Цитата | Статус |")
        lines.append("|---|-----------|-----------|--------|--------|")
        
        for i, sol in enumerate(solutions, 1):
            # Обрезаем длинные тексты
            req_text = sol.requirement_text[:80] + "..." if len(sol.requirement_text) > 80 else sol.requirement_text
            location = sol.location or "Не найдено"
            quote = sol.quote[:60] + "..." if sol.quote and len(sol.quote) > 60 else (sol.quote or "—")
            
            # Статус
            if sol.is_implemented:
                status = "✅ Найдено"
            else:
                status = "❌ Не найдено"
            
            lines.append(f"| {i} | {req_text} | {location} | {quote} | {status} |")
        
        return "\n".join(lines)

    def generate_summary(self, report: SearchReport) -> str:
        """
        Генерирует текстовое резюме отчёта.

        Args:
            report: SearchReport

        Returns:
            Текстовое резюме
        """
        lines = [
            f"📊 Отчёт о поиске технических решений",
            f"{'='*50}",
            f"Задание: {report.assignment_name}",
            f"ТУ: {report.tu_name}",
            f"Время проверки: {report.searched_at}",
            f"",
            f"📈 Статистика:",
            f"  Всего требований: {report.total_requirements}",
            f"  Найдено реализаций: {report.implemented_count}",
            f"  Не найдено: {report.not_found_count}",
            f"  Покрытие: {report.coverage_percentage:.1f}%",
            f"  Средняя уверенность: {report.average_confidence:.2f}",
            f"",
        ]
        
        if report.not_found_count > 0:
            lines.append("⚠️ Требования без реализации:")
            for sol in report.solutions:
                if not sol.is_implemented:
                    lines.append(f"  - [{sol.requirement_id}] {sol.requirement_text[:100]}")
            lines.append("")
        
        lines.append("📋 Таблица перекрёстных ссылок:")
        lines.append(report.cross_reference_table)
        
        return "\n".join(lines)