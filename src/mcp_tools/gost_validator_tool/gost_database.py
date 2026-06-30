"""
База данных нормативных документов (ГОСТ, СНиП, СП, ПУЭ).

Для MVP используется JSON-файл с примерами.
В продакшене нужно подключить:
- API Росстандарта
- КонсультантПлюс
- ГОСТ Эксперт
- Или парсить сайт https://docs.cntd.ru/

Структура данных:
{
    "ГОСТ Р 50571.5.52-2011": {
        "name": "Электроустановки низковольтные...",
        "status": "replaced",
        "replacement": "ГОСТ Р 50571.5.52-2023",
        "valid_from": "2013-01-01",
        "valid_until": "2024-01-01",
        "comment": "Заменён с 01.01.2024"
    }
}
"""

import json
from pathlib import Path
from typing import Dict, List, Optional

from src.mcp_tools.gost_validator_tool.models import GOSTReference, GOSTStatus
from src.config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


# Пример базы данных (для MVP)
# В реальности это должно загружаться из внешнего источника
SAMPLE_GOST_DB = {
    "ГОСТ Р 50571.5.52-2011": {
        "name": "Электроустановки низковольтные. Выбор и монтаж электрооборудования. Электропроводки",
        "status": "replaced",
        "replacement": "ГОСТ Р 50571.5.52-2023",
        "valid_from": "2013-07-01",
        "valid_until": "2024-01-01",
        "comment": "Заменён с 01.01.2024"
    },
    "ГОСТ Р 50571.5.52-2023": {
        "name": "Электроустановки низковольтные. Выбор и монтаж электрооборудования. Электропроводки",
        "status": "active",
        "replacement": None,
        "valid_from": "2024-01-01",
        "valid_until": None,
        "comment": "Действующий"
    },
    "СП 256.1325800.2016": {
        "name": "Электроустановки жилых и общественных зданий. Правила проектирования и монтажа",
        "status": "active",
        "replacement": None,
        "valid_from": "2017-03-01",
        "valid_until": None,
        "comment": "Действующий"
    },
    "СНиП 3.05.06-85": {
        "name": "Электротехнические устройства",
        "status": "replaced",
        "replacement": "СП 76.13330.2016",
        "valid_from": "1986-01-01",
        "valid_until": "2017-01-01",
        "comment": "Заменён на СП 76.13330.2016"
    },
    "ПУЭ-7": {
        "name": "Правила устройства электроустановок. Издание 7",
        "status": "active",
        "replacement": None,
        "valid_from": "2003-01-01",
        "valid_until": None,
        "comment": "Действующий (с изменениями)"
    },
    "ГОСТ 24291-90": {
        "name": "Надёжность восстанавливаемых изделий. Термины и определения",
        "status": "cancelled",
        "replacement": None,
        "valid_from": "1990-01-01",
        "valid_until": "2015-01-01",
        "comment": "Отменён без замены"
    },
}


class GOSTDatabase:
    """
    Менеджер базы данных нормативных документов.
    """

    def __init__(self, db_path: Path | None = None):
        """
        Args:
            db_path: Путь к JSON-файлу с базой ГОСТов.
                    Если None, используется встроенная база.
        """
        self.db_path = db_path or settings.knowledge_base_dir / "gost_db" / "gost_database.json"
        self._db: Dict[str, dict] = {}
        
        # Загружаем базу
        self._load_database()
        
        logger.info(
            "GOST Database загружена",
            entries=len(self._db),
            path=str(self.db_path),
        )

    def _load_database(self):
        """Загружает базу данных из файла или использует встроенную."""
        if self.db_path.exists():
            try:
                self._db = json.loads(self.db_path.read_text(encoding="utf-8"))
                logger.info("База загружена из файла", entries=len(self._db))
            except Exception as e:
                logger.error("Ошибка загрузки базы", error=str(e))
                self._db = SAMPLE_GOST_DB.copy()
        else:
            # Создаём файл с примерами
            self._db = SAMPLE_GOST_DB.copy()
            self._save_database()
            logger.info("Создана база данных с примерами")

    def _save_database(self):
        """Сохраняет базу в JSON."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.db_path.write_text(
            json.dumps(self._db, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def get_gost(self, gost_number: str) -> GOSTReference | None:
        """
        Получает информацию о ГОСТ по номеру.

        Args:
            gost_number: Номер ГОСТ (например, "ГОСТ Р 50571.5.52-2011")

        Returns:
            GOSTReference или None, если не найден
        """
        # Нормализуем номер (убираем лишние пробелы)
        normalized = " ".join(gost_number.split())
        
        # Ищем точное совпадение
        if normalized in self._db:
            data = self._db[normalized]
            return GOSTReference(
                number=normalized,
                name=data.get("name"),
                status=GOSTStatus(data["status"]),
                replacement=data.get("replacement"),
                valid_from=data.get("valid_from"),
                valid_until=data.get("valid_until"),
                comment=data.get("comment"),
            )
        
        # Ищем частичное совпадение (без года)
        for key, data in self._db.items():
            if normalized.split("-")[0] in key or key.split("-")[0] in normalized:
                logger.debug("Найдено частичное совпадение", query=normalized, match=key)
                return GOSTReference(
                    number=key,
                    name=data.get("name"),
                    status=GOSTStatus(data["status"]),
                    replacement=data.get("replacement"),
                    valid_from=data.get("valid_from"),
                    valid_until=data.get("valid_until"),
                    comment=data.get("comment"),
                )
        
        logger.debug("ГОСТ не найден в базе", number=normalized)
        return None

    def check_status(self, gost_number: str) -> GOSTReference:
        """
        Проверяет статус ГОСТ. Если не найден — возвращает UNKNOWN.

        Args:
            gost_number: Номер ГОСТ

        Returns:
            GOSTReference со статусом
        """
        result = self.get_gost(gost_number)
        
        if result is None:
            return GOSTReference(
                number=gost_number,
                status=GOSTStatus.UNKNOWN,
                comment="Не найден в базе данных",
            )
        
        return result

    def add_gost(self, gost_ref: GOSTReference):
        """
        Добавляет или обновляет запись в базе.

        Args:
            gost_ref: Информация о ГОСТе
        """
        self._db[gost_ref.number] = {
            "name": gost_ref.name,
            "status": gost_ref.status.value,
            "replacement": gost_ref.replacement,
            "valid_from": str(gost_ref.valid_from) if gost_ref.valid_from else None,
            "valid_until": str(gost_ref.valid_until) if gost_ref.valid_until else None,
            "comment": gost_ref.comment,
        }
        self._save_database()
        logger.info("ГОСТ добавлен в базу", number=gost_ref.number)

    def get_all(self) -> List[GOSTReference]:
        """Возвращает все записи из базы."""
        return [
            GOSTReference(
                number=key,
                name=data.get("name"),
                status=GOSTStatus(data["status"]),
                replacement=data.get("replacement"),
                valid_from=data.get("valid_from"),
                valid_until=data.get("valid_until"),
                comment=data.get("comment"),
            )
            for key, data in self._db.items()
        ]

    def search_by_name(self, query: str) -> List[GOSTReference]:
        """
        Поиск ГОСТов по названию (для RAG).

        Args:
            query: Поисковый запрос

        Returns:
            Список найденных ГОСТов
        """
        query_lower = query.lower()
        results = []
        
        for key, data in self._db.items():
            name = data.get("name", "").lower()
            if query_lower in name.lower() or query_lower in key.lower():
                results.append(GOSTReference(
                    number=key,
                    name=data.get("name"),
                    status=GOSTStatus(data["status"]),
                    replacement=data.get("replacement"),
                    comment=data.get("comment"),
                ))
        
        return results