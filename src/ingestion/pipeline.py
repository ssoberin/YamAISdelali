"""
Основной пайплайн обработки документов.

Определяет тип обработки (OCR или парсинг),
запускает RAG-индексацию, отслеживает прогресс.

Использование:
    from src.ingestion.pipeline import IngestionPipeline

    pipeline = IngestionPipeline(collection_name="project_docs")
    
    # Обработка одного файла
    result = pipeline.process_file(
        file_path=Path("задание.pdf"),
        document_type="assignment"
    )
    
    # Пакетная обработка
    results = pipeline.process_batch([
        (Path("ту.pdf"), "tu"),
        (Path("проект.docx"), "project_doc"),
    ])
"""

from pathlib import Path
from typing import List, Tuple, Dict, Any

from src.rag.rag_pipeline import RAGPipeline
from src.ingestion.file_uploader import FileUploader
from src.ingestion.status_tracker import status_tracker, ProcessingStatus
from src.utils.parsers import parse_document
from src.utils.logger import get_logger

logger = get_logger(__name__)


class IngestionPipeline:
    """
    Пайплайн обработки документов: от файла до индексации в RAG.
    """

    def __init__(
        self,
        collection_name: str = "default",
        file_uploader: FileUploader | None = None,
        rag_pipeline: RAGPipeline | None = None,
    ):
        """
        Args:
            collection_name: Название коллекции в RAG
            file_uploader: Менеджер загрузки файлов
            rag_pipeline: RAG пайплайн для индексации
        """
        self.collection_name = collection_name
        self.file_uploader = file_uploader or FileUploader()
        self.rag_pipeline = rag_pipeline or RAGPipeline(collection_name=collection_name)
        
        logger.info(
            "IngestionPipeline инициализирован",
            collection=collection_name,
        )

    def process_file(
        self,
        file_path: Path,
        document_type: str = "unknown",
        use_ocr: bool | None = None,
    ) -> Dict[str, Any]:
        """
        Обрабатывает один файл: загружает, парсит, индексирует.

        Args:
            file_path: Путь к файлу
            document_type: Тип документа
            use_ocr: Принудительно использовать OCR (True) или нет (False).
                    Если None — определяется автоматически.

        Returns:
            Словарь с результатами:
            {
                "doc_id": "...",
                "chunks_count": 42,
                "status": "completed",
                "error": None
            }
        """
        logger.info(
            "Начало обработки файла",
            file=str(file_path),
            type=document_type,
        )
        
        # Регистрируем задачу
        task_id = status_tracker.start_task(
            filename=file_path.name,
            total_steps=4,
        )
        
        try:
            # Шаг 1: Загрузка
            doc_id = self.file_uploader.upload_from_path(
                file_path=file_path,
                document_type=document_type,
                task_id=task_id,
            )
            
            # Шаг 2: Парсинг / OCR
            status_tracker.update_progress(
                task_id, step=2,
                message="Извлечение текста...",
                status=ProcessingStatus.PARSING,
            )
            
            text = self._extract_text(file_path, use_ocr=use_ocr)
            
            if not text.strip():
                raise ValueError("Не удалось извлечь текст из документа")
            
            logger.info("Текст извлечён", chars=len(text))
            
            # Шаг 3: Индексация в RAG
            status_tracker.update_progress(
                task_id, step=3,
                message="Индексация в RAG...",
                status=ProcessingStatus.INDEXING,
            )
            
            chunks_count = self.rag_pipeline.ingest_text(
                text=text,
                metadata={
                    "document_type": document_type,
                    "filename": file_path.name,
                    "file_path": str(file_path),
                },
                document_id=doc_id,
            )
            
            # Шаг 4: Завершение
            status_tracker.update_progress(
                task_id, step=4,
                message="Готово!",
                status=ProcessingStatus.COMPLETED,
            )
            
            result = {
                "doc_id": doc_id,
                "chunks_count": chunks_count,
                "status": "completed",
                "error": None,
            }
            
            status_tracker.complete_task(task_id, result=result)
            
            logger.info(
                "Файл обработан",
                doc_id=doc_id,
                chunks=chunks_count,
            )
            
            return result

        except Exception as e:
            logger.error("Ошибка обработки файла", file=str(file_path), error=str(e))
            status_tracker.fail_task(task_id, str(e))
            
            return {
                "doc_id": None,
                "chunks_count": 0,
                "status": "failed",
                "error": str(e),
            }

    def process_batch(
        self,
        files: List[Tuple[Path, str]],
    ) -> List[Dict[str, Any]]:
        """
        Пакетная обработка нескольких файлов.

        Args:
            files: Список кортежей (путь, тип_документа)

        Returns:
            Список результатов обработки

        Пример:
            results = pipeline.process_batch([
                (Path("задание.pdf"), "assignment"),
                (Path("ту.docx"), "tu"),
            ])
        """
        logger.info("Начало пакетной обработки", files_count=len(files))
        
        results = []
        for i, (file_path, doc_type) in enumerate(files, 1):
            logger.info(f"Обработка файла {i}/{len(files)}", file=str(file_path))
            
            result = self.process_file(file_path, document_type=doc_type)
            results.append(result)
        
        completed = sum(1 for r in results if r["status"] == "completed")
        failed = sum(1 for r in results if r["status"] == "failed")
        
        logger.info(
            "Пакетная обработка завершена",
            total=len(files),
            completed=completed,
            failed=failed,
        )
        
        return results

    def _extract_text(
        self,
        file_path: Path,
        use_ocr: bool | None = None,
    ) -> str:
        """
        Извлекает текст из файла.

        Если use_ocr=None, пытается сначала обычный парсинг.
        Если текст пустой — автоматически переключается на OCR.

        Args:
            file_path: Путь к файлу
            use_ocr: Принудительное использование OCR

        Returns:
            Извлечённый текст
        """
        ext = file_path.suffix.lower()
        
        # Для изображений — только OCR
        if ext in (".jpg", ".jpeg", ".png", ".tiff", ".tif"):
            return self._ocr_extract(file_path)
        
        # Для PDF/DOCX/TXT — пробуем парсинг
        if use_ocr is False:
            return parse_document(file_path)
        
        # Пробуем обычный парсинг
        try:
            text = parse_document(file_path)
            
            # Если текст пустой и OCR разрешён — пробуем OCR
            if not text.strip() and use_ocr is None and ext == ".pdf":
                logger.info("Текст не извлечён, пробуем OCR", file=str(file_path))
                return self._ocr_extract(file_path)
            
            return text
            
        except Exception as e:
            logger.warning("Парсинг не удался", error=str(e))
            
            # Если OCR разрешён — пробуем его
            if use_ocr is not False:
                logger.info("Переключаемся на OCR", file=str(file_path))
                return self._ocr_extract(file_path)
            
            raise

    def _ocr_extract(self, file_path: Path) -> str:
        """
        Извлекает текст через OCR.
        
        TODO: В Фазе 6 заменим на реальный вызов OCR tool.
        Сейчас — заглушка.
        """
        logger.warning(
            "OCR вызов — заглушка. В Фазе 6 будет реализован полноценно.",
            file=str(file_path),
        )
        
        # Временная заглушка — возвращаем пустую строку
        # В Фазе 6 здесь будет вызов ocr_tool
        return ""

    def get_ingestion_stats(self) -> Dict[str, Any]:
        """Статистика ingestion pipeline."""
        return {
            "collection": self.collection_name,
            "rag_stats": self.rag_pipeline.get_stats(),
            "active_tasks": len(status_tracker.get_active_tasks()),
            "total_tasks": len(status_tracker.get_all_tasks()),
        }