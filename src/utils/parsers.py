"""
Парсеры документов: извлечение текста из PDF, DOCX, TXT.

Для сканированных PDF используется OCR (см. mcp_tools/ocr_tool).
Этот модуль работает только с документами, где текст уже есть.

Использование:
    from src.utils.parsers import parse_document

    text = parse_document(Path("задание.pdf"))
"""

from pathlib import Path
from typing import Any
from pypdf import PdfReader
from docx import Document

from src.utils.logger import get_logger

logger = get_logger(__name__)


def parse_document(file_path: Path) -> str:
    """
    Универсальный парсер — определяет тип файла и вызывает нужный парсер.

    Args:
        file_path: Путь к документу

    Returns:
        Извлечённый текст

    Raises:
        ValueError: Если формат не поддерживается
    """
    ext = file_path.suffix.lower()

    parsers = {
        ".pdf": parse_pdf,
        ".docx": parse_docx,
        ".doc": parse_docx,  # Старый формат — пробуем тот же парсер
        ".txt": parse_txt,
        ".md": parse_txt,
    }

    parser_func = parsers.get(ext)
    if parser_func is None:
        raise ValueError(
            f"Неподдерживаемый формат '{ext}'. "
            f"Поддерживаются: {list(parsers.keys())}"
        )

    logger.info("Парсинг документа", file=str(file_path), format=ext)
    text = parser_func(file_path)
    logger.info("Документ распарсен", chars=len(text))
    return text


def parse_pdf(file_path: Path) -> str:
    """
    Извлекает текст из PDF.

    Использует pypdf (быстрый, чистый текст).
    Если текст не извлечён (скан), вернёт пустую строку —
    тогда нужно использовать OCR.
    """
    try:
        

        reader = PdfReader(file_path)
        pages = []
        for i, page in enumerate(reader.pages):
            text = page.extract_text()
            if text:
                pages.append(text)

        full_text = "\n\n".join(pages)

        if not full_text.strip():
            logger.warning(
                "PDF не содержит извлекаемого текста — вероятно, это скан. "
                "Используйте OCR.",
                file=str(file_path),
            )

        return full_text

    except Exception as e:
        logger.error("Ошибка парсинга PDF", file=str(file_path), error=str(e))
        raise


def parse_docx(file_path: Path) -> str:
    """Извлекает текст из DOCX (Word)."""
    try:
        

        doc = Document(file_path)
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]

        # Добавляем текст из таблиц
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text for cell in row.cells)
                if row_text.strip():
                    paragraphs.append(row_text)

        return "\n\n".join(paragraphs)

    except Exception as e:
        logger.error("Ошибка парсинга DOCX", file=str(file_path), error=str(e))
        raise


def parse_txt(file_path: Path) -> str:
    """Читает обычный текстовый файл."""
    try:
        # Пробуем разные кодировки
        for encoding in ["utf-8", "cp1251", "latin-1"]:
            try:
                return file_path.read_text(encoding=encoding)
            except UnicodeDecodeError:
                continue
        raise ValueError(f"Не удалось определить кодировку файла {file_path}")

    except Exception as e:
        logger.error("Ошибка чтения TXT", file=str(file_path), error=str(e))
        raise


def parse_document_with_metadata(file_path: Path) -> dict[str, Any]:
    """
    Возвращает текст + метаданные документа.
    Нужно для RAG (чтобы знать источник каждого чанка).

    Returns:
        dict с полями:
            - text: извлечённый текст
            - filename: имя файла
            - file_path: полный путь
            - file_size: размер в байтах
            - pages: количество страниц (для PDF)
    """
    text = parse_document(file_path)

    metadata = {
        "filename": file_path.name,
        "file_path": str(file_path),
        "file_size": file_path.stat().st_size,
        "extension": file_path.suffix.lower(),
    }

    # Для PDF считаем страницы
    if file_path.suffix.lower() == ".pdf":
        try:
            
            metadata["pages"] = len(PdfReader(file_path).pages)
        except Exception:
            metadata["pages"] = 0

    return {"text": text, "metadata": metadata}