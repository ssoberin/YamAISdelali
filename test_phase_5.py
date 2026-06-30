"""Тестирование Фазы 5: Ingestion Pipeline."""

from pathlib import Path
from src.ingestion.status_tracker import status_tracker, ProcessingStatus
from src.ingestion.file_uploader import FileUploader
from src.ingestion.pipeline import IngestionPipeline

def test_status_tracker():
    print("🧪 Тест StatusTracker...")
    
    task_id = status_tracker.start_task("test.pdf", total_steps=3)
    assert task_id is not None
    
    status_tracker.update_progress(task_id, step=1, message="Загрузка...")
    status_tracker.update_progress(task_id, step=2, message="Обработка...")
    status_tracker.complete_task(task_id, result={"chunks": 10})
    
    status = status_tracker.get_status(task_id)
    assert status.status == ProcessingStatus.COMPLETED
    assert status.progress == 1.0
    
    print(f"✅ StatusTracker работает (задача: {task_id})")

def test_file_uploader():
    print("\n🧪 Тест FileUploader...")
    
    uploader = FileUploader()
    
    # Создаём тестовый файл
    test_file = Path("test_upload.txt")
    test_file.write_text("Тестовый документ для загрузки", encoding="utf-8")
    
    doc_id = uploader.upload_from_path(test_file, document_type="assignment")
    assert doc_id is not None
    
    # Проверяем, что документ сохранён
    docs = uploader.list_documents(document_type="assignment")
    assert any(d.id == doc_id for d in docs)
    
    # Чистим
    uploader.delete_document(doc_id)
    test_file.unlink()
    
    print(f"✅ FileUploader работает (doc_id: {doc_id})")

def test_ingestion_pipeline():
    print("\n🧪 Тест IngestionPipeline...")
    
    pipeline = IngestionPipeline(collection_name="test_ingestion")
    pipeline.rag_pipeline.clear_collection()
    
    # Создаём тестовый файл
    test_file = Path("test_ingest.txt")
    test_content = """
    Задание на проектирование подстанции.
    1. Установить трансформаторы мощностью 40 МВА.
    2. Предусмотреть АВР на стороне 10 кВ.
    3. Обеспечить заземление согласно ПУЭ.
    """ * 10  # Умножаем для создания нескольких чанков
    
    test_file.write_text(test_content, encoding="utf-8")
    
    # Обрабатываем файл
    result = pipeline.process_file(
        file_path=test_file,
        document_type="assignment",
    )
    
    print(f"✅ Статус: {result['status']}")
    print(f"✅ Чанков: {result['chunks_count']}")
    print(f"✅ Doc ID: {result['doc_id']}")
    
    assert result["status"] == "completed"
    assert result["chunks_count"] > 0
    
    # Проверяем, что документы проиндексированы
    stats = pipeline.get_ingestion_stats()
    print(f"✅ Статистика: {stats['rag_stats']}")
    
    # Тест поиска
    results = pipeline.rag_pipeline.search("мощность трансформаторов", n_results=2)
    print(f"✅ Поиск: найдено {len(results)} результатов")
    
    # Чистим
    test_file.unlink()
    pipeline.rag_pipeline.clear_collection()
    
    print("\n✅ IngestionPipeline работает!")

if __name__ == "__main__":
    print("🚀 Запуск тестов Фазы 5...\n")
    
    try:
        test_status_tracker()
        test_file_uploader()
        test_ingestion_pipeline()
        
        print("\n Все тесты Фазы 5 пройдены!")
    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()