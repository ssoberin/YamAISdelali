"""
Ретривер документов для RAG.

Ищет релевантные фрагменты документов по запросу пользователя.
Использует семантический поиск через эмбеддинги.

Использование:
    from src.rag.retriever import Retriever
    from src.rag.embeddings import EmbeddingModel
    from src.rag.vector_store import VectorStore

    retriever = Retriever(embedding_model, vector_store)
    results = retriever.retrieve("Какие требования к мощности?", n_results=5)
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass

from src.rag.embeddings import EmbeddingModel
from src.rag.vector_store import VectorStore
from src.config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class RetrievalResult:
    """Результат поиска одного документа."""
    
    text: str                    # Текст найденного фрагмента
    score: float                 # Оценка сходства (0-1, где 1 = идентично)
    metadata: Dict[str, Any]     # Метаданные документа
    chunk_id: str                # ID чанка
    document_id: str             # ID документа


class Retriever:
    """
    Ищет релевантные документы по запросу.
    """

    def __init__(
        self,
        embedding_model: EmbeddingModel,
        vector_store: VectorStore,
        top_k: int | None = None,
    ):
        """
        Args:
            embedding_model: Модель для создания эмбеддингов
            vector_store: Векторное хранилище
            top_k: Количество результатов по умолчанию
        """
        self.embedding_model = embedding_model
        self.vector_store = vector_store
        self.top_k = top_k or settings.rag.top_k
        
        logger.info(
            "Retriever инициализирован",
            collection=vector_store.collection_name,
            top_k=self.top_k,
        )

    def retrieve(
        self,
        query: str,
        n_results: int | None = None,
        where: Dict[str, Any] | None = None,
        min_score: float = 0.0,
    ) -> List[RetrievalResult]:
        """
        Ищет релевантные документы по текстовому запросу.

        Args:
            query: Текстовый запрос
            n_results: Количество результатов (по умолчанию self.top_k)
            where: Фильтр по метаданным
            min_score: Минимальная оценка сходства (0-1)

        Returns:
            Список RetrievalResult, отсортированный по убыванию score

        Пример:
            results = retriever.retrieve(
                "Требования к мощности трансформатора",
                n_results=5,
                where={"document_type": "tu"}
            )
        """
        if not query or not query.strip():
            logger.warning("Пустой запрос для поиска")
            return []

        k = n_results or self.top_k
        
        logger.info(
            "Поиск документов",
            query=query[:100],
            n_results=k,
            where=where,
        )

        try:
            # Создаём эмбеддинг запроса
            query_embedding = self.embedding_model.embed_text(query)
            
            # Ищем в векторном хранилище
            search_results = self.vector_store.search(
                query_embedding=query_embedding.tolist(),
                n_results=k,
                where=where,
            )
            
            # Преобразуем результаты в RetrievalResult
            results = []
            
            if not search_results["ids"] or not search_results["ids"][0]:
                logger.info("Ничего не найдено")
                return []
            
            for i, doc_id in enumerate(search_results["ids"][0]):
                distance = search_results["distances"][0][i]
                # ChromaDB возвращает distance (0 = идентично), конвертируем в similarity
                score = 1.0 - distance
                
                # Фильтруем по минимальной оценке
                if score < min_score:
                    continue
                
                result = RetrievalResult(
                    text=search_results["documents"][0][i],
                    score=score,
                    metadata=search_results["metadatas"][0][i],
                    chunk_id=doc_id,
                    document_id=search_results["metadatas"][0][i].get("document_id", "unknown"),
                )
                results.append(result)
            
            # Сортируем по убыванию score
            results.sort(key=lambda x: x.score, reverse=True)
            
            logger.info(
                "Поиск завершён",
                found=len(results),
                top_score=results[0].score if results else 0,
            )
            
            return results

        except Exception as e:
            logger.error("Ошибка поиска", error=str(e))
            raise

    def retrieve_with_context(
        self,
        query: str,
        n_results: int | None = None,
        context_chars: int = 500,
    ) -> str:
        """
        Ищет документы и формирует контекст для LLM.

        Args:
            query: Текстовый запрос
            n_results: Количество результатов
            context_chars: Максимальная длина контекста в символах

        Returns:
            Строка с контекстом для передачи в LLM

        Пример:
            context = retriever.retrieve_with_context("Требования к заземлению")
            prompt = f"Контекст:\n{context}\n\nВопрос: {query}"
        """
        results = self.retrieve(query, n_results=n_results)
        
        if not results:
            return ""
        
        # Формируем контекст
        context_parts = []
        total_chars = 0
        
        for i, result in enumerate(results, 1):
            # Добавляем метаданные
            source = result.metadata.get("file_name", "unknown")
            chunk_idx = result.metadata.get("chunk_index", "?")
            
            header = f"[Источник {i}: {source}, фрагмент {chunk_idx}]"
            text = result.text.strip()
            
            # Проверяем лимит символов
            if total_chars + len(header) + len(text) > context_chars:
                # Обрезаем последний фрагмент
                remaining = context_chars - total_chars - len(header)
                if remaining > 100:  # Минимум 100 символов
                    text = text[:remaining] + "..."
                else:
                    break
            
            context_parts.append(f"{header}\n{text}")
            total_chars += len(header) + len(text)
        
        context = "\n\n---\n\n".join(context_parts)
        
        logger.info(
            "Контекст сформирован",
            fragments=len(context_parts),
            total_chars=len(context),
        )
        
        return context