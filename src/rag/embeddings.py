"""
Модуль для создания эмбеддингов (векторных представлений текста).

Использует sentence-transformers с моделью, поддерживающей русский язык.
Эмбеддинги нужны для семантического поиска в векторной БД.

Использование:
    from src.rag.embeddings import EmbeddingModel

    model = EmbeddingModel()
    embedding = model.embed_text("Текст для векторизации")
    # embedding.shape = (1024,) — вектор из 1024 чисел
"""

from typing import List, Union
import numpy as np
from sentence_transformers import SentenceTransformer

from src.config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


class EmbeddingModel:
    """
    Обёртка над sentence-transformers для создания эмбеддингов.
    """

    def __init__(self, model_name: str | None = None):
        """
        Args:
            model_name: Название модели из Hugging Face.
                       По умолчанию берётся из settings.rag.embedding_model
        """
        self.model_name = model_name or settings.rag.embedding_model
        self.dimension = settings.rag.embedding_dimension
        
        logger.info("Загрузка модели эмбеддингов", model=self.model_name)
        
        try:
            self.model = SentenceTransformer(self.model_name)
            logger.info(
                "Модель загружена",
                model=self.model_name,
                dimension=self.model.get_sentence_embedding_dimension(),
            )
        except Exception as e:
            logger.error("Ошибка загрузки модели", model=self.model_name, error=str(e))
            raise

    def embed_text(self, text: str) -> np.ndarray:
        """
        Создаёт эмбеддинг для одного текста.

        Args:
            text: Входной текст

        Returns:
            numpy array с вектором (dimension,)

        Пример:
            >>> model = EmbeddingModel()
            >>> vec = model.embed_text("Привет, мир")
            >>> vec.shape
            (1024,)
        """
        if not text or not text.strip():
            logger.warning("Пустой текст для эмбеддинга")
            return np.zeros(self.dimension)

        try:
            embedding = self.model.encode(
                text,
                convert_to_numpy=True,
                normalize_embeddings=True,  # Нормализация для cosine similarity
            )
            return embedding
        except Exception as e:
            logger.error("Ошибка создания эмбеддинга", error=str(e))
            raise

    def embed_batch(
        self, 
        texts: List[str], 
        batch_size: int = 32,
        show_progress: bool = False,
    ) -> np.ndarray:
        """
        Создаёт эмбеддинги для списка текстов (эффективнее, чем по одному).

        Args:
            texts: Список текстов
            batch_size: Размер батча для обработки
            show_progress: Показывать прогресс-бар

        Returns:
            numpy array с векторами (len(texts), dimension)

        Пример:
            >>> texts = ["Текст 1", "Текст 2", "Текст 3"]
            >>> vecs = model.embed_batch(texts)
            >>> vecs.shape
            (3, 1024)
        """
        if not texts:
            return np.array([])

        # Фильтруем пустые тексты
        valid_texts = [t for t in texts if t and t.strip()]
        if len(valid_texts) != len(texts):
            logger.warning(
                "Пропущены пустые тексты",
                total=len(texts),
                valid=len(valid_texts),
            )

        if not valid_texts:
            return np.zeros((len(texts), self.dimension))

        try:
            embeddings = self.model.encode(
                valid_texts,
                batch_size=batch_size,
                convert_to_numpy=True,
                normalize_embeddings=True,
                show_progress_bar=show_progress,
            )
            
            logger.debug(
                "Батч эмбеддингов создан",
                count=len(valid_texts),
                shape=embeddings.shape,
            )
            
            return embeddings
        except Exception as e:
            logger.error("Ошибка батч-эмбеддинга", error=str(e))
            raise

    def similarity(self, text1: str, text2: str) -> float:
        """
        Вычисляет косинусное сходство между двумя текстами.

        Args:
            text1: Первый текст
            text2: Второй текст

        Returns:
            Значение от 0 до 1 (1 = идентичны по смыслу)

        Пример:
            >>> model.similarity("Привет", "Здравствуйте")
            0.85
        """
        vec1 = self.embed_text(text1)
        vec2 = self.embed_text(text2)
        
        # Cosine similarity (векторы уже нормализованы)
        return float(np.dot(vec1, vec2))