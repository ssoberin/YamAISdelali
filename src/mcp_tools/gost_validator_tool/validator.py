"""
Валидатор ссылок на ГОСТ и НТД.

Извлекает ссылки из текста и проверяет их актуальность.
"""

import re
from typing import List
from datetime import datetime

from src.mcp_tools.gost_validator_tool.models import (
    GOSTReference,
    GOSTStatus,
    GOSTValidationReport,
)
from src.mcp_tools.gost_validator_tool.gost_database import GOSTDatabase
from src.agent.llm_client import LLMClient
from src.agent.prompt_templates import Prompts
from src.utils.logger import get_logger

logger = get_logger(__name__)


class GOSTValidator:
    """
    Валидатор ссылок на нормативные документы.
    """

    def __init__(
        self,
        gost_db: GOSTDatabase | None = None,
        llm_client: LLMClient | None = None,
    ):
        """
        Args:
            gost_db: База данных ГОСТов
            llm_client: Клиент LLM для извлечения ссылок
        """
        self.gost_db = gost_db or GOSTDatabase()
        self.llm_client = llm_client or LLMClient()
        
        logger.info("GOST Validator инициализирован")

    def extract_gost_references(self, text: str) -> List[str]:
        """
        Извлекает ссылки на ГОСТ из текста с помощью LLM.

        Args:
            text: Текст документа

        Returns:
            Список номеров ГОСТ (например, ["ГОСТ Р 50571.5.52-2011", "СП 256.1325800.2016"])
        """
        logger.info("Извлечение ссылок на ГОСТ", text_length=len(text))
        
        try:
            # Формируем промпт
            prompt = Prompts.GOST_EXTRACTION.format(text=text[:10000])  # Ограничиваем длину
            
            # Вызываем LLM
            response = self.llm_client.chat_json(
                messages=[{"role": "user", "content": prompt}],
                system_prompt=Prompts.SYSTEM_PROMPT,
            )
            
            # Парсим ответ
            if isinstance(response, list):
                references = [item.get("number", "") for item in response if isinstance(item, dict)]
            else:
                logger.warning("LLM вернул неожиданный формат", response_type=type(response))
                references = []
            
            logger.info("Ссылки извлечены", count=len(references))
            return references

        except Exception as e:
            logger.error("Ошибка извлечения ссылок", error=str(e))
            # Fallback: регулярные выражения
            return self._extract_with_regex(text)

    def _extract_with_regex(self, text: str) -> List[str]:
        """
        Резервный метод: извлечение ссылок через регулярные выражения.
        """
        patterns = [
            r'ГОСТ\s+[Р]?[\s\d\.\-]+',
            r'СП\s+[\d\.\-]+',
            r'СНиП\s+[\d\.\-]+',
            r'ПУЭ[\-\d]*',
            r'СанПиН\s+[\d\.\-]+',
        ]
        
        references = []
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            references.extend(matches)
        
        # Убираем дубликаты
        return list(set([ref.strip() for ref in references]))

    def validate_references(
        self,
        references: List[str],
        document_name: str = "unknown",
    ) -> GOSTValidationReport:
        """
        Проверяет актуальность списка ссылок.

        Args:
            references: Список номеров ГОСТ
            document_name: Название проверенного документа

        Returns:
            GOSTValidationReport с результатами проверки
        """
        logger.info("Проверка актуальности ссылок", count=len(references))
        
        checked_references = []
        recommendations = []
        
        for ref_number in references:
            # Проверяем статус
            ref = self.gost_db.check_status(ref_number)
            checked_references.append(ref)
            
            # Формируем рекомендации для устаревших
            if ref.status == GOSTStatus.REPLACED and ref.replacement:
                recommendations.append(
                    f"⚠️ {ref.number} заменён на {ref.replacement}. "
                    f"Рекомендуется обновить ссылку в документе."
                )
            elif ref.status == GOSTStatus.CANCELLED:
                recommendations.append(
                    f"❌ {ref.number} отменён. {ref.comment or 'Необходимо найти актуальный аналог.'}"
                )
            elif ref.status == GOSTStatus.UNKNOWN:
                recommendations.append(
                    f"❓ {ref.number} не найден в базе. Проверьте корректность ссылки."
                )
        
        # Статистика
        active_count = sum(1 for r in checked_references if r.status == GOSTStatus.ACTIVE)
        replaced_count = sum(1 for r in checked_references if r.status == GOSTStatus.REPLACED)
        cancelled_count = sum(1 for r in checked_references if r.status == GOSTStatus.CANCELLED)
        unknown_count = sum(1 for r in checked_references if r.status == GOSTStatus.UNKNOWN)
        
        report = GOSTValidationReport(
            document_name=document_name,
            checked_at=datetime.now().isoformat(),
            total_references=len(checked_references),
            active_count=active_count,
            replaced_count=replaced_count,
            cancelled_count=cancelled_count,
            unknown_count=unknown_count,
            references=checked_references,
            recommendations=recommendations,
        )
        
        logger.info(
            "Проверка завершена",
            total=report.total_references,
            active=active_count,
            replaced=replaced_count,
            cancelled=cancelled_count,
            unknown=unknown_count,
        )
        
        return report

    def validate_document(
        self,
        text: str,
        document_name: str = "unknown",
    ) -> GOSTValidationReport:
        """
        Полный цикл: извлечение ссылок + проверка актуальности.

        Args:
            text: Текст документа
            document_name: Название документа

        Returns:
            GOSTValidationReport
        """
        logger.info("Начало валидации документа", document=document_name)
        
        # Шаг 1: Извлекаем ссылки
        references = self.extract_gost_references(text)
        
        if not references:
            logger.warning("Ссылки на ГОСТ не найдены")
            return GOSTValidationReport(
                document_name=document_name,
                checked_at=datetime.now().isoformat(),
                total_references=0,
                active_count=0,
                replaced_count=0,
                cancelled_count=0,
                unknown_count=0,
                references=[],
                recommendations=["Ссылки на нормативные документы не найдены в тексте."],
            )
        
        # Шаг 2: Проверяем актуальность
        report = self.validate_references(references, document_name)
        
        logger.info(
            "Валидация завершена",
            document=document_name,
            has_outdated=report.has_outdated,
        )
        
        return report