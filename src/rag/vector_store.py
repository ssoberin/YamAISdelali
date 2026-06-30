"""
Векторное хранилище на базе ChromaDB.

ChromaDB — встраиваемая векторная БД, идеально подходит для MVP.
Поддерживает:
- Хранение эмбеддингов + метаданных + текстов
- Быстрый поиск по cosine similarity
- Фильтрацию по метаданным

Использование:
    from src.rag.vector_store import VectorStore

    store = VectorStore(collection_name="gost_docs")
    store.add_documents(
        texts=["Текст 1", "Текст 2"],
        embeddings=[vec1, vec2],
        metadatas=[{"source": "doc1.pdf"}, {"source": "doc2.pdf"}],
        ids=["id1", "id2"],
    )
    
    results = store.search(query_embedding, n_results=5)
"""

from typing import List, Dict, Any, Optional
from pathlib import Path

import chromadb
from chromadb.config import Settings

from src.config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


class VectorStore:
    """
    Обёртка над ChromaDB для работы с векторным хранилищем.
    """

    def __init__(
        self,
        collection_name: str = "default",
        persist_directory: Path | None = None,
    ):
        """
        Args:
            collection_name: Название коллекции (как таблица в БД)
            persist_directory: Путь к папке для сохранения БД
        """
        self.collection_name = collection_name
        self.persist_dir = persist_directory or settings.rag.vector_store_dir
        
        # Создаём директорию, если её нет
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(
            "Инициализация VectorStore",
            collection=collection_name,
            persist_dir=str(self.persist_dir),
        )
        
        # Инициализируем ChromaDB клиент
        self.client = chromadb.PersistentClient(path=persist_directory)
        
        # Получаем или создаём коллекцию
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},  # Используем cosine similarity
        )
        
        logger.info(
            "Коллекция готова",
            collection=collection_name,
            count=self.collection.count(),
        )

    def add_documents(
        self,
        texts: List[str],
        embeddings: List[List[float]],
        metadatas: List[Dict[str, Any]],
        ids: List[str],
    ) -> None:
        """
        Добавляет документы в хранилище.

        Args:
            texts: Список текстов
            embeddings: Список эмбеддингов (векторов)
            metadatas: Список метаданных для каждого документа
            ids: Список уникальных ID для каждого документа

        Пример:
            store.add_documents(
                texts=["Текст 1", "Текст 2"],
                embeddings=[[0.1, 0.2, ...], [0.3, 0.4, ...]],
                metadatas=[{"source": "doc1"}, {"source": "doc2"}],
                ids=["id1", "id2"],
            )
        """
        if not texts:
            logger.warning("Пустой список документов для добавления")
            return

        # Проверяем согласованность данных
        if not (len(texts) == len(embeddings) == len(metadatas) == len(ids)):
            raise ValueError(
                f"Несогласованные длины: texts={len(texts)}, "
                f"embeddings={len(embeddings)}, metadatas={len(metadatas)}, ids={len(ids)}"
            )

        try:
            self.collection.add(
                documents=texts,
                embeddings=embeddings,
                metadatas=metadatas,
                ids=ids,
            )
            
            logger.info(
                "Документы добавлены",
                count=len(texts),
                total_in_collection=self.collection.count(),
            )
        except Exception as e:
            logger.error("Ошибка добавления документов", error=str(e))
            raise

    def search(
        self,
        query_embedding: List[float],
        n_results: int = 5,
        where: Dict[str, Any] | None = None,
    ) -> Dict[str, Any]:
        """
        Ищет похожие документы по эмбеддингу запроса.

        Args:
            query_embedding: Вектор запроса
            n_results: Количество результатов
            where: Фильтр по метаданным (например, {"source": "gost.pdf"})

        Returns:
            Словарь с результатами:
            {
                "ids": [["id1", "id2", ...]],
                "documents": [["text1", "text2", ...]],
                "metadatas": [[{"source": "..."}, ...]],
                "distances": [[0.1, 0.2, ...]],  # 0 = идентичны, 1 =完全不同
            }

        Пример:
            results = store.search(query_vec, n_results=3)
            for doc, dist in zip(results["documents"][0], results["distances"][0]):
                print(f"Similarity: {1 - dist:.2f}, Text: {doc[:100]}")
        """
        try:
            query_params = {
                "query_embeddings": [query_embedding],
                "n_results": n_results,
                "include": ["documents", "metadatas", "distances"],
            }
            
            if where:
                query_params["where"] = where
            
            results = self.collection.query(**query_params)
            
            logger.debug(
                "Поиск выполнен",
                n_results=n_results,
                found=len(results["ids"][0]) if results["ids"] else 0,
            )
            
            return results
        except Exception as e:
            logger.error("Ошибка поиска", error=str(e))
            raise

    def delete_documents(
        self,
        ids: List[str] | None = None,
        where: Dict[str, Any] | None = None,
    ) -> None:
        """
        Удаляет документы из хранилища.

        Args:
            ids: Список ID для удаления
            where: Фильтр по метаданным для удаления
        """
        try:
            delete_params = {}
            if ids:
                delete_params["ids"] = ids
            if where:
                delete_params["where"] = where
            
            if not delete_params:
                logger.warning("Не указаны критерии удаления")
                return
            
            self.collection.delete(**delete_params)
            logger.info("Документы удалены", params=delete_params)
        except Exception as e:
            logger.error("Ошибка удаления", error=str(e))
            raise

    def get_collection_stats(self) -> Dict[str, Any]:
        """Возвращает статистику по коллекции."""
        return {
            "name": self.collection_name,
            "count": self.collection.count(),
            "persist_dir": str(self.persist_dir),
        }


    def clear_collection(self):
        try:
            self.client.delete_collection(self.collection_name)
        except Exception:
            pass

        self.collection = self.client.get_or_create_collection(name=self.collection_name)