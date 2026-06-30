"""
Модуль для разбиения документов на чанки (фрагменты).

Нужен для подготовки текста перед векторизацией.
Слишком большие чанки не поместятся в контекст LLM.
Слишком маленькие потеряют смысл.

Использование:
    from src.rag.chunker import DocumentChunker

    chunker = DocumentChunker(chunk_size=1000, chunk_overlap=200)
    chunks = chunker.chunk_document(text, metadata={"source": "doc.pdf"})
"""

from dataclasses import dataclass
from typing import List, Optional

from src.config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class Chunk:
    """Представляет один фрагмент документа."""
    
    text: str                    # Текст чанка
    chunk_id: str                # Уникальный ID
    metadata: dict               # Метаданные (источник, страница и т.д.)
    chunk_index: int             # Индекс чанка в документе
    start_char: int              # Позиция начала в оригинальном тексте
    end_char: int                # Позиция конца в оригинальном тексте


class DocumentChunker:
    """
    Разбивает текст на перекрывающиеся чанки.
    
    Перекрытие (overlap) нужно, чтобы не терять контекст на границах чанков.
    """

    def __init__(
        self,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
    ):
        """
        Args:
            chunk_size: Размер чанка в символах (по умолчанию из settings)
            chunk_overlap: Перекрытие между чанками в символах
        """
        self.chunk_size = chunk_size or settings.rag.chunk_size
        self.chunk_overlap = chunk_overlap or settings.rag.chunk_overlap
        
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("Overlap должен быть меньше chunk_size")
        
        logger.info(
            "Chunker инициализирован",
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
        )

    def chunk_document(
        self,
        text: str,
        metadata: dict | None = None,
        document_id: str = "doc",
    ) -> List[Chunk]:
        """
        Разбивает документ на чанки.

        Args:
            text: Полный текст документа
            metadata: Метаданные документа (источник, автор и т.д.)
            document_id: ID документа (для генерации ID чанков)

        Returns:
            Список Chunk объектов

        Пример:
            >>> chunks = chunker.chunk_document(long_text, {"source": "gost.pdf"})
            >>> len(chunks)
            42
        """
        if not text or not text.strip():
            logger.warning("Пустой документ для чанкинга")
            return []

        metadata = metadata or {}
        chunks = []
        
        # Разбиваем на чанки с перекрытием
        start = 0
        chunk_index = 0
        
        while start < len(text):
            end = min(start + self.chunk_size, len(text))
            chunk_text = text[start:end].strip()

            if chunk_text:
                chunk_id = f"{document_id}_chunk_{chunk_index}"
                chunks.append(Chunk(
                    text=chunk_text,
                    chunk_id=chunk_id,
                    metadata={**metadata, "chunk_id": chunk_id, "document_id": document_id},
                    chunk_index=chunk_index,
                    start_char=start,
                    end_char=end,
                ))
                chunk_index += 1

            if end == len(text):
                break

            start = end - self.chunk_overlap
        
        logger.info(
            "Документ разбит на чанки",
            document_id=document_id,
            chunks_count=len(chunks),
            avg_chunk_size=sum(len(c.text) for c in chunks) / max(len(chunks), 1),
        )
        
        return chunks

    def chunk_by_paragraphs(
        self,
        text: str,
        metadata: dict | None = None,
        document_id: str = "doc",
    ) -> List[Chunk]:
        """
        Альтернативный метод: разбивает по параграфам.
        Полезно для структурированных документов.

        Параграфы короче chunk_size объединяются.
        Параграфы длиннее chunk_size разбиваются дальше.
        """
        metadata = metadata or {}
        paragraphs = text.split("\n\n")
        paragraphs = [p.strip() for p in paragraphs if p.strip()]
        
        chunks = []
        current_text = ""
        current_start = 0
        chunk_index = 0
        
        for para in paragraphs:
            # Если текущий параграф + новый превышают chunk_size
            if len(current_text) + len(para) > self.chunk_size and current_text:
                # Сохраняем накопленный текст как чанк
                chunk_id = f"{document_id}_chunk_{chunk_index}"
                chunks.append(Chunk(
                    text=current_text.strip(),
                    chunk_id=chunk_id,
                    metadata={**metadata, "chunk_id": chunk_id},
                    chunk_index=chunk_index,
                    start_char=current_start,
                    end_char=current_start + len(current_text),
                ))
                chunk_index += 1
                
                # Начинаем новый чанк с перекрытием
                if self.chunk_overlap > 0:
                    overlap_text = current_text[-self.chunk_overlap:]
                    current_text = overlap_text + "\n\n" + para
                else:
                    current_text = para
                    current_start = current_start + len(current_text)
            else:
                current_text += "\n\n" + para if current_text else para
        
        # Добавляем последний чанк
        if current_text.strip():
            chunk_id = f"{document_id}_chunk_{chunk_index}"
            chunks.append(Chunk(
                text=current_text.strip(),
                chunk_id=chunk_id,
                metadata={**metadata, "chunk_id": chunk_id},
                chunk_index=chunk_index,
                start_char=current_start,
                end_char=current_start + len(current_text),
            ))
        
        logger.info(
            "Документ разбит по параграфам",
            paragraphs=len(paragraphs),
            chunks=len(chunks),
        )
        
        return chunks