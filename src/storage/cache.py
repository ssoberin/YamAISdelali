"""
Простой дисковый кэш для результатов операций.

Использует файловую систему — каждый кэш-ключ = отдельный файл.
Автоматически очищает устаревшие записи.

Использование:
    from src.storage.cache import cache

    # Сохранить
    cache.set("ocr_doc123", {"text": "...", "confidence": 0.95})

    # Получить
    result = cache.get("ocr_doc123")

    # С функцией-обёрткой (автоматически кэширует результат)
    @cache.memoize(ttl=3600)
    def expensive_operation(x):
        return x * 2
"""

import hashlib
import json
import time
from pathlib import Path
from typing import Any, Callable

from src.config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


class DiskCache:
    """
    Файловый кэш с TTL (временем жизни).

    Структура папки cache/:
        cache/
        ├── abc123.json  (ключ=abc123, данные в JSON)
        ├── def456.json
        ── ...
    """

    def __init__(self, cache_dir: Path | None = None, default_ttl: int = 3600):
        """
        Args:
            cache_dir: Папка для кэша (по умолчанию storage/cache/)
            default_ttl: Время жизни записи в секундах (по умолчанию 1 час)
        """
        self.cache_dir = cache_dir or settings.storage_dir / "cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.default_ttl = default_ttl

    def _key_to_path(self, key: str) -> Path:
        """Превращает ключ в путь к файлу (хэш, чтобы не было проблем с именами)."""
        key_hash = hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]
        return self.cache_dir / f"{key_hash}.json"

    def get(self, key: str) -> Any | None:
        """
        Получить значение из кэша.

        Returns:
            Сохранённое значение или None, если:
            - Ключа нет
            - Запись устарела (TTL истёк)
        """
        path = self._key_to_path(key)
        if not path.exists():
            return None

        try:
            data = json.loads(path.read_text(encoding="utf-8"))

            # Проверяем TTL
            if time.time() - data["timestamp"] > data["ttl"]:
                logger.debug("Кэш устарел", key=key)
                path.unlink()  # Удаляем устаревшую запись
                return None

            return data["value"]

        except Exception as e:
            logger.warning("Ошибка чтения кэша", key=key, error=str(e))
            return None

    def set(self, key: str, value: Any, ttl: int | None = None) -> None:
        """
        Сохранить значение в кэш.

        Args:
            key: Уникальный ключ
            value: Любое JSON-сериализуемое значение
            ttl: Время жизни в секундах (по умолчанию self.default_ttl)
        """
        path = self._key_to_path(key)
        data = {
            "key": key,
            "value": value,
            "timestamp": time.time(),
            "ttl": ttl or self.default_ttl,
        }
        path.write_text(
            json.dumps(data, ensure_ascii=False, default=str),
            encoding="utf-8",
        )
        logger.debug("Кэш сохранён", key=key, ttl=ttl or self.default_ttl)

    def delete(self, key: str) -> bool:
        """Удалить запись из кэша."""
        path = self._key_to_path(key)
        if path.exists():
            path.unlink()
            return True
        return False

    def clear(self) -> int:
        """Очистить весь кэш. Возвращает количество удалённых файлов."""
        count = 0
        for path in self.cache_dir.glob("*.json"):
            path.unlink()
            count += 1
        logger.info("Кэш очищен", removed=count)
        return count

    def memoize(self, ttl: int | None = None):
        """
        Декоратор для автоматического кэширования результатов функции.

        Пример:
            @cache.memoize(ttl=3600)
            def parse_pdf(path):
                # тяжёлая операция
                return text

            # Первый вызов — выполнит функцию
            # Второй вызов с тем же аргументом — вернёт из кэша
        """
        def decorator(func: Callable) -> Callable:
            def wrapper(*args, **kwargs):
                # Формируем ключ из имени функции + аргументов
                key_parts = [func.__name__] + [str(a) for a in args]
                key_parts += [f"{k}={v}" for k, v in sorted(kwargs.items())]
                key = "|".join(key_parts)

                # Проверяем кэш
                cached = self.get(key)
                if cached is not None:
                    logger.debug("Кэш-хит", func=func.__name__)
                    return cached

                # Выполняем функцию
                result = func(*args, **kwargs)

                # Сохраняем в кэш
                self.set(key, result, ttl=ttl)
                return result

            wrapper.__name__ = func.__name__
            wrapper.__doc__ = func.__doc__
            return wrapper
        return decorator


# Глобальный экземпляр кэша
cache = DiskCache()