"""
Загрузчик документов для RAG.

Извлекает текст из файлов разных форматов и возвращает
готовый для обработки текст с метаданными.

Использование:
    from src.rag.document_loader import DocumentLoader

    loader = DocumentLoader()
    result = loader.load(Path("документ.pdf"))
    
    print(result["text"])       # Извлечённый текст
    print(result["metadata"])   # Метаданные (источник, страницы и т.д.)
"""

from pathlib import Path
from typing import Dict, Any, List

from src.utils.logger import get_logger
from src.utils.parsers import parse_document, parse_document_with_metadata

logger = get_logger(__name__)


class DocumentLoader:
    """
    Загружает документы и подготавливает их для RAG.
    """

    def __init__(self):
        logger.info("DocumentLoader инициализирован")

    def load(self, file_path: Path) -> Dict[str, Any]:
        """
        Загружает один документ.

        Args:
            file_path: Путь к файлу

        Returns:
            Словарь с полями:
            - text: извлечённый текст
            - metadata: метаданные документа
            - file_path: путь к файлу

        Raises:
            FileNotFoundError: Если файл не найден
            ValueError: Если формат не поддерживается
        """
        if not file_path.exists():
            raise FileNotFoundError(f"Файл не найден: {file_path}")

        logger.info("Загрузка документа", file=str(file_path))

        try:
            result = parse_document_with_metadata(file_path)
            
            # Добавляем дополнительную информацию
            result["metadata"]["file_path"] = str(file_path)
            result["metadata"]["file_name"] = file_path.name
            result["metadata"]["file_extension"] = file_path.suffix.lower()
            
            logger.info(
                "Документ загружен",
                file=str(file_path),
                chars=len(result["text"]),
                pages=result["metadata"].get("pages", 0),
            )
            
            return result

        except Exception as e:
            logger.error("Ошибка загрузки документа", file=str(file_path), error=str(e))
            raise

    def load_multiple(self, file_paths: List[Path]) -> List[Dict[str, Any]]:
        """
        Загружает несколько документов.

        Args:
            file_paths: Список путей к файлам

        Returns:
            Список результатов загрузки

        Пример:
            results = loader.load_multiple([Path("doc1.pdf"), Path("doc2.docx")])
        """
        results = []
        for i, file_path in enumerate(file_paths, 1):
            logger.info(f"Загрузка документа {i}/{len(file_paths)}", file=str(file_path))
            try:
                result = self.load(file_path)
                results.append(result)
            except Exception as e:
                logger.error(
                    "Пропуск документа из-за ошибки",
                    file=str(file_path),
                    error=str(e),
                )
                # Продолжаем загрузку остальных документов
        
        logger.info("Загрузка документов завершена", total=len(file_paths), loaded=len(results))
        return results

    def load_from_text(
        self,
        text: str,
        metadata: Dict[str, Any] | None = None,
        source_name: str = "text_input",
    ) -> Dict[str, Any]:
        """
        Загружает текст напрямую (без файла).

        Args:
            text: Текст для загрузки
            metadata: Дополнительные метаданные
            source_name: Название источника

        Returns:
            Словарь с полями text и metadata

        Пример:
            result = loader.load_from_text(
                "Текст документа...",
                metadata={"type": "gost"},
                source_name="gost_2023"
            )
        """
        metadata = metadata or {}
        metadata["source_name"] = source_name
        metadata["source_type"] = "text_input"
        
        logger.info(
            "Загрузка текста напрямую",
            source=source_name,
            chars=len(text),
        )
        
        return {
            "text": text,
            "metadata": metadata,
        }