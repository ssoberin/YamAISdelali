"""
Общие вспомогательные функции для всего приложения.
"""

import hashlib
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from src.config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


def generate_id(prefix: str = "") -> str:
    """
    Генерирует уникальный ID.

    Args:
        prefix: Опциональный префикс (например, "doc", "task")

    Returns:
        Строка вида "doc_a1b2c3d4" или просто UUID

    Пример:
        >>> generate_id("doc")
        'doc_f47ac10b'
    """
    short_id = uuid.uuid4().hex[:8]
    return f"{prefix}_{short_id}" if prefix else short_id


def hash_file(file_path: Path) -> str:
    """
    Вычисляет SHA256-хэш файла (для дедупликации и кэша).

    Args:
        file_path: Путь к файлу

    Returns:
        Hex-строка хэша

    Пример:
        >>> hash_file(Path("document.pdf"))
        'e3b0c44298fc1c149afbf4c8996fb924...'
    """
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        # Читаем чанками, чтобы не грузить большие файлы в память
        for chunk in iter(lambda: f.read(8192), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def hash_text(text: str) -> str:
    """Хэш текста (для кэширования результатов)."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def validate_file(file_path: Path) -> None:
    """
    Проверяет файл перед загрузкой:
    - Существует ли
    - Допустимое ли расширение
    - Не превышает ли размер

    Raises:
        FileNotFoundError: Файл не найден
        ValueError: Недопустимое расширение или размер
    """
    if not file_path.exists():
        raise FileNotFoundError(f"Файл не найден: {file_path}")

    if not file_path.is_file():
        raise ValueError(f"Путь не является файлом: {file_path}")

    ext = file_path.suffix.lower().lstrip(".")
    if ext not in settings.app.allowed_extensions:
        raise ValueError(
            f"Недопустимое расширение '.{ext}'. "
            f"Разрешены: {settings.app.allowed_extensions}"
        )

    max_size = settings.app.max_file_size_mb * 1024 * 1024
    if file_path.stat().st_size > max_size:
        raise ValueError(
            f"Файл слишком большой: {file_path.stat().st_size / 1024 / 1024:.1f} МБ "
            f"(максимум {settings.app.max_file_size_mb} МБ)"
        )


def sanitize_filename(filename: str) -> str:
    """
    Очищает имя файла от опасных символов.

    Пример:
        >>> sanitize_filename("doc (1).pdf")
        'doc_1.pdf'
    """
    import re
    # Заменяем всё, кроме букв, цифр, точек и дефисов
    cleaned = re.sub(r'[^\w\.\-]', '_', filename)
    # Убираем множественные подчёркивания
    cleaned = re.sub(r'_+', '_', cleaned)
    return cleaned.strip('_')


def format_duration(seconds: float) -> str:
    """
    Форматирует длительность в читаемый вид.

    Пример:
        >>> format_duration(125.5)
        '2м 5с'
    """
    if seconds < 60:
        return f"{seconds:.1f}с"
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{minutes}м {secs}с"


def now_iso() -> str:
    """Текущее время в ISO-формате."""
    return datetime.now().isoformat(timespec="seconds")