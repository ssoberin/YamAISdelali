"""Быстрая проверка Фазы 2."""

from pathlib import Path
from src.utils.logger import get_logger
from src.utils.helpers import generate_id, hash_text, format_duration
from src.utils.parsers import parse_document
from src.storage.document_store import DocumentStore
from src.storage.cache import cache

logger = get_logger(__name__)


def test_logger():
    logger.info("Тест логгера", test=True)
    print("✅ Logger работает")


def test_helpers():
    assert len(generate_id("test")) > 5
    assert len(hash_text("hello")) == 64
    assert "1м 30с" == format_duration(90)
    print("✅ Helpers работают")


def test_document_store():
    store = DocumentStore()
    # Сохраняем тестовый файл
    test_content = "Тестовый документ для проверки"
    doc_id = store.save(test_content, "test.txt", "assignment")
    
    # Получаем обратно
    record = store.get(doc_id)
    assert record is not None
    assert record.original_filename == "test.txt"
    
    # Чистим за собой
    store.delete(doc_id)
    print("✅ DocumentStore работает")


def test_cache():
    cache.set("test_key", {"data": 123}, ttl=60)
    result = cache.get("test_key")
    assert result == {"data": 123}
    
    cache.delete("test_key")
    assert cache.get("test_key") is None
    print("✅ Cache работает")


if __name__ == "__main__":
    test_logger()
    test_helpers()
    test_document_store()
    test_cache()
    print("\n🎉 Все тесты Фазы 2 пройдены!")