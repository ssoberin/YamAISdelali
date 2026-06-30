"""
Приём файлов от UI (Streamlit).

Обёртка над DocumentStore с добавлением:
- Валидации файлов
- Определения типа документа
- Интеграции со StatusTracker

Использование:
    from src.ingestion.file_uploader import FileUploader

    uploader = FileUploader()
    doc_id = uploader.upload(
        file_content=b"...",
        filename="задание.pdf",
        document_type="assignment"
    )
"""

from pathlib import Path
from typing import Optional

from src.storage.document_store import DocumentStore
from src.ingestion.status_tracker import status_tracker, ProcessingStatus
from src.utils.helpers import validate_file
from src.utils.logger import get_logger

logger = get_logger(__name__)


# Маппинг типов документов (для UI)
DOCUMENT_TYPES = {
    "assignment": "Задание на проектирование",
    "tu": "Технические условия",
    "project_doc": "Проектная документация",
    "power_scheme": "Схема выдачи мощности",
    "gost": "ГОСТ / НТД",
    "unknown": "Неизвестный тип",
}


class FileUploader:
    """
    Менеджер загрузки файлов от UI.
    """

    def __init__(self, document_store: DocumentStore | None = None):
        self.store = document_store or DocumentStore()
        logger.info("FileUploader инициализирован")

    def upload(
        self,
        file_content: bytes | str,
        filename: str,
        document_type: str = "unknown",
        task_id: str | None = None,
    ) -> str:
        """
        Загружает файл от пользователя.

        Args:
            file_content: Содержимое файла (байты или строка)
            filename: Имя файла
            document_type: Тип документа (assignment/tu/project_doc/power_scheme)
            task_id: ID задачи из StatusTracker (для обновления прогресса)

        Returns:
            doc_id: ID сохранённого документа

        Raises:
            ValueError: Если файл не прошёл валидацию
        """
        # Обновляем статус
        if task_id:
            status_tracker.update_progress(
                task_id,
                step=1,
                message=f"Загрузка файла: {filename}",
                status=ProcessingStatus.UPLOADING,
            )
        
        logger.info(
            "Загрузка файла",
            filename=filename,
            type=document_type,
        )
        
        try:
            # Сохраняем файл
            doc_id = self.store.save(
                file_content=file_content,
                original_filename=filename,
                document_type=document_type,
            )
            
            logger.info("Файл загружен", doc_id=doc_id)
            return doc_id
            
        except Exception as e:
            logger.error("Ошибка загрузки файла", filename=filename, error=str(e))
            if task_id:
                status_tracker.fail_task(task_id, str(e))
            raise

    def upload_from_path(
        self,
        file_path: Path,
        document_type: str = "unknown",
        task_id: str | None = None,
    ) -> str:
        """
        Загружает файл с диска (для тестирования или пакетной обработки).

        Args:
            file_path: Путь к файлу
            document_type: Тип документа
            task_id: ID задачи

        Returns:
            doc_id: ID сохранённого документа
        """
        # Валидация
        validate_file(file_path)
        
        # Читаем файл
        file_content = file_path.read_bytes()
        
        return self.upload(
            file_content=file_content,
            filename=file_path.name,
            document_type=document_type,
            task_id=task_id,
        )

    def get_document_path(self, doc_id: str) -> Path | None:
        """Получить путь к файлу по ID."""
        return self.store.get_path(doc_id)

    def list_documents(self, document_type: str | None = None):
        """Список загруженных документов."""
        return self.store.list_documents(document_type=document_type)

    def delete_document(self, doc_id: str) -> bool:
        """Удалить документ."""
        return self.store.delete(doc_id)