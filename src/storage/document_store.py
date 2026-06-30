"""
Хранилище загруженных документов.

Управляет папкой storage/uploads/:
- Сохраняет файлы с уникальными именами
- Ведёт реестр загруженных файлов
- Позволяет получать файлы по ID

Использование:
    from src.storage.document_store import DocumentStore

    store = DocumentStore()
    doc_id = store.save(uploaded_file, "задание.pdf")
    doc = store.get(doc_id)
"""

import shutil
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from src.config import settings
from src.utils.helpers import generate_id, hash_file, sanitize_filename
from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class DocumentRecord:
    """Запись о загруженном документе."""

    id: str
    original_filename: str
    stored_path: Path
    file_hash: str
    file_size: int
    uploaded_at: str
    document_type: str = "unknown"  # assignment, tu, project_doc, power_scheme


class DocumentStore:
    """
    Менеджер загруженных документов.

    Структура папки uploads/:
        uploads/
        ├── doc_a1b2c3d4_задание.pdf
        ├── doc_e5f6g7h8_ту.docx
        └── registry.json  (реестр всех документов)
    """

    def __init__(self, uploads_dir: Path | None = None):
        self.uploads_dir = uploads_dir or settings.storage_dir / "uploads"
        self.uploads_dir.mkdir(parents=True, exist_ok=True)
        self._registry: dict[str, DocumentRecord] = {}
        self._load_registry()

    @property
    def registry_path(self) -> Path:
        return self.uploads_dir / "registry.json"

    def save(self, file_content: bytes | str, original_filename: str, document_type: str = "unknown") -> str:
        """
        Сохраняет загруженный файл.

        Args:
            file_content: Байты файла ИЛИ строка (будет закодирована в UTF-8)
            original_filename: Исходное имя файла
            document_type: Тип документа (assignment/tu/project_doc/power_scheme)

        Returns:
            ID сохранённого документа

        Пример:
            doc_id = store.save(b"binary content", "scan.pdf", "assignment")
            doc_id = store.save("текстовый контент", "doc.txt", "assignment")
        """
        doc_id = generate_id("doc")
        safe_name = sanitize_filename(original_filename)
        stored_name = f"{doc_id}_{safe_name}"
        stored_path = self.uploads_dir / stored_name

        # Конвертируем строку в байты, если нужно
        if isinstance(file_content, str):
            file_content = file_content.encode("utf-8")

        # Записываем файл
        stored_path.write_bytes(file_content)

        # Создаём запись
        record = DocumentRecord(
            id=doc_id,
            original_filename=original_filename,
            stored_path=stored_path,
            file_hash=hash_file(stored_path),
            file_size=stored_path.stat().st_size,
            uploaded_at=datetime.now().isoformat(timespec="seconds"),
            document_type=document_type,
        )

        self._registry[doc_id] = record
        self._save_registry()

        logger.info(
            "Документ сохранён",
            doc_id=doc_id,
            filename=original_filename,
            size_mb=record.file_size / 1024 / 1024,
        )

        return doc_id

    def get(self, doc_id: str) -> DocumentRecord | None:
        """Получить запись о документе по ID."""
        return self._registry.get(doc_id)

    def get_path(self, doc_id: str) -> Path | None:
        """Получить путь к файлу по ID."""
        record = self.get(doc_id)
        return record.stored_path if record else None

    def list_documents(
        self, document_type: str | None = None
    ) -> list[DocumentRecord]:
        """
        Список всех документов, опционально отфильтрованных по типу.

        Пример:
            tu_docs = store.list_documents(document_type="tu")
        """
        docs = list(self._registry.values())
        if document_type:
            docs = [d for d in docs if d.document_type == document_type]
        return docs

    def delete(self, doc_id: str) -> bool:
        """Удалить документ с диска и из реестра."""
        record = self.get(doc_id)
        if not record:
            return False

        if record.stored_path.exists():
            record.stored_path.unlink()

        del self._registry[doc_id]
        self._save_registry()

        logger.info("Документ удалён", doc_id=doc_id)
        return True

    def clear_all(self) -> int:
        """Удалить все документы. Возвращает количество удалённых."""
        count = len(self._registry)
        for record in self._registry.values():
            if record.stored_path.exists():
                record.stored_path.unlink()
        self._registry.clear()
        self._save_registry()
        logger.info("Все документы удалены", count=count)
        return count

    # ─────────────────────────────────────────────────────────
    # Внутренние методы для работы с реестром
    # ─────────────────────────────────────────────────────────

    def _load_registry(self) -> None:
        """Загружает реестр из JSON при старте."""
        import json

        if self.registry_path.exists():
            try:
                data = json.loads(self.registry_path.read_text(encoding="utf-8"))
                self._registry = {
                    doc_id: DocumentRecord(**doc_data)
                    for doc_id, doc_data in data.items()
                }
                logger.info("Реестр загружен", docs=len(self._registry))
            except Exception as e:
                logger.error("Ошибка загрузки реестра", error=str(e))

    def _save_registry(self) -> None:
        """Сохраняет реестр в JSON."""
        import json

        data = {
            doc_id: {
                "id": rec.id,
                "original_filename": rec.original_filename,
                "stored_path": str(rec.stored_path),
                "file_hash": rec.file_hash,
                "file_size": rec.file_size,
                "uploaded_at": rec.uploaded_at,
                "document_type": rec.document_type,
            }
            for doc_id, rec in self._registry.items()
        }
        self.registry_path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )