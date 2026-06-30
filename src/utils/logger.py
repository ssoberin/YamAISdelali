"""
Настройка логирования для всего приложения.

Использует structlog для структурированных логов.
В режиме debug — цветной вывод в консоль.
В режиме production — JSON-формат.

Использование:
    from src.utils.logger import get_logger

    logger = get_logger(__name__)
    logger.info("Начинаю обработку", document_id="doc_123")
"""

import logging
import sys
from pathlib import Path

import structlog
from src.config import settings


def setup_logging() -> None:
    """
    Инициализирует систему логирования.
    Вызывается один раз при старте приложения.
    """
    # Уровень логирования из config
    log_level = getattr(logging, settings.app.log_level.upper(), logging.INFO)

    # Настройка стандартного logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=log_level,
    )

    # Настройка structlog
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.StackInfoRenderer(),
            structlog.dev.set_exc_info,
            structlog.processors.TimeStamper(fmt="%Y-%m-%d %H:%M:%S", utc=False),
            # В режиме debug — красивый вывод, иначе JSON
            structlog.dev.ConsoleRenderer() if settings.app.debug
            else structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """
    Получает именованный логгер.

    Args:
        name: Обычно передают __name__ модуля

    Returns:
        Структурированный логгер

    Пример:
        logger = get_logger(__name__)
        logger.info("Документ обработан", pages=5, duration_ms=1200)
    """
    return structlog.get_logger(name)


# Автоматическая инициализация при импорте
setup_logging()