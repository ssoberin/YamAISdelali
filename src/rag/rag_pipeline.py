"""
Основной RAG пайплайн.

Объединяет все компоненты RAG в единый интерфейс:
- Загрузка документов
- Индексация (чанкинг + эмбеддинги + сохранение)
- Поиск релевантных фрагментов
- Генерация ответов с контекстом

Использование:
    from src.rag.rag_pipeline import RAGPipeline

    rag = RAGPipeline(collection_name="project_docs")
    
    # Индексация документа
    rag.ingest_document(Path("задание.pdf"), metadata={"type": "assignment"})
    
    # Поиск
    results = rag.search("Требования к мощности", n_results=5)
    
    # Вопрос-ответ
    answer = rag.query("Какие требования к заземлению?")
"""

from pathlib import Path
from typing import List, Dict, Any, Optional

from src.rag.embeddings import EmbeddingModel
from src.rag.chunker import DocumentChunker
from src.rag.vector_store import VectorStore
from src.rag.document_loader import DocumentLoader
from src.rag.retriever import Retriever, RetrievalResult
from src.agent.llm_client import LLMClient
from src.agent.prompt_templates import Prompts
from src.config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


class RAGPipeline:
    """
    Основной пайплайн RAG.
    """

    def __init__(
        self,
        collection_name: str = "default",
        llm_client: LLMClient | None = None,
    ):
        """
        Args:
            collection_name: Название коллекции в векторном хранилище
            llm_client: Клиент LLM для генерации ответов (опционально)
        """
        self.collection_name = collection_name
        
        # Инициализируем компоненты
        logger.info("Инициализация RAG пайплайна", collection=collection_name)
        
        self.embedding_model = EmbeddingModel()
        self.chunker = DocumentChunker()
        self.vector_store = VectorStore(collection_name=collection_name)
        self.document_loader = DocumentLoader()
        self.retriever = Retriever(self.embedding_model, self.vector_store)
        self.llm_client = llm_client
        
        logger.info("RAG пайплайн готов к работе")

    def ingest_document(
        self,
        file_path: Path,
        metadata: Dict[str, Any] | None = None,
        document_id: str | None = None,
    ) -> int:
        """
        Индексирует документ: загружает, разбивает на чанки, создаёт эмбеддинги, сохраняет.

        Args:
            file_path: Путь к файлу
            metadata: Дополнительные метаданные
            document_id: ID документа (если None, генерируется автоматически)

        Returns:
            Количество добавленных чанков

        Пример:
            chunks_count = rag.ingest_document(
                Path("задание.pdf"),
                metadata={"type": "assignment", "project": "ПС-110кВ"}
            )
        """
        metadata = metadata or {}
        
        # Генерируем document_id, если не указан
        if not document_id:
            from src.utils.helpers import generate_id
            document_id = generate_id("doc")
        
        logger.info(
            "Начало индексации документа",
            file=str(file_path),
            document_id=document_id,
        )

        try:
            # 1. Загружаем документ
            doc_data = self.document_loader.load(file_path)
            text = doc_data["text"]
            doc_metadata = {**doc_data["metadata"], **metadata}
            
            if not text.strip():
                logger.warning("Документ пустой", file=str(file_path))
                return 0
            
            # 2. Разбиваем на чанки
            chunks = self.chunker.chunk_document(
                text=text,
                metadata=doc_metadata,
                document_id=document_id,
            )
            
            if not chunks:
                logger.warning("Не удалось разбить документ на чанки")
                return 0
            
            # 3. Создаём эмбеддинги
            texts = [chunk.text for chunk in chunks]
            embeddings = self.embedding_model.embed_batch(texts)
            
            # 4. Сохраняем в векторное хранилище
            self.vector_store.add_documents(
                texts=texts,
                embeddings=embeddings.tolist(),
                metadatas=[chunk.metadata for chunk in chunks],
                ids=[chunk.chunk_id for chunk in chunks],
            )
            
            logger.info(
                "Документ проиндексирован",
                document_id=document_id,
                chunks=len(chunks),
            )
            
            return len(chunks)

        except Exception as e:
            logger.error("Ошибка индексации документа", file=str(file_path), error=str(e))
            raise

    def ingest_text(
        self,
        text: str,
        metadata: Dict[str, Any] | None = None,
        document_id: str | None = None,
    ) -> int:
        """
        Индексирует текст напрямую (без файла).

        Args:
            text: Текст для индексации
            metadata: Метаданные
            document_id: ID документа

        Returns:
            Количество добавленных чанков
        """
        metadata = metadata or {}
        
        if not document_id:
            from src.utils.helpers import generate_id
            document_id = generate_id("doc")
        
        logger.info("Индексация текста", document_id=document_id, chars=len(text))
        
        try:
            # Разбиваем на чанки
            chunks = self.chunker.chunk_document(
                text=text,
                metadata=metadata,
                document_id=document_id,
            )
            
            if not chunks:
                return 0
            
            # Создаём эмбеддинги
            texts = [chunk.text for chunk in chunks]
            embeddings = self.embedding_model.embed_batch(texts)
            
            # Сохраняем
            self.vector_store.add_documents(
                texts=texts,
                embeddings=embeddings.tolist(),
                metadatas=[chunk.metadata for chunk in chunks],
                ids=[chunk.chunk_id for chunk in chunks],
            )
            
            logger.info("Текст проиндексирован", chunks=len(chunks))
            return len(chunks)

        except Exception as e:
            logger.error("Ошибка индексации текста", error=str(e))
            raise

    def search(
        self,
        query: str,
        n_results: int | None = None,
        where: Dict[str, Any] | None = None,
        min_score: float = 0.0,
    ) -> List[RetrievalResult]:
        """
        Ищет релевантные фрагменты по запросу.

        Args:
            query: Текстовый запрос
            n_results: Количество результатов
            where: Фильтр по метаданным
            min_score: Минимальная оценка сходства

        Returns:
            Список RetrievalResult

        Пример:
            results = rag.search("Требования к мощности", n_results=5)
            for r in results:
                print(f"Score: {r.score:.2f}, Text: {r.text[:100]}")
        """
        return self.retriever.retrieve(
            query=query,
            n_results=n_results,
            where=where,
            min_score=min_score,
        )

    def query(
        self,
        question: str,
        n_results: int | None = None,
        context_chars: int = 3000,
    ) -> str:
        """
        Отвечает на вопрос с использованием RAG.

        1. Ищет релевантные фрагменты
        2. Формирует контекст
        3. Отправляет вопрос + контекст в LLM
        4. Возвращает ответ

        Args:
            question: Вопрос пользователя
            n_results: Количество фрагментов для поиска
            context_chars: Максимальная длина контекста

        Returns:
            Ответ LLM

        Пример:
            answer = rag.query("Какие требования к заземлению?")
        """
        if not self.llm_client:
            raise ValueError("LLM клиент не инициализирован. Передай llm_client в конструктор.")
        
        logger.info("RAG запрос", question=question[:100])
        
        try:
            # 1. Ищем релевантные фрагменты
            context = self.retriever.retrieve_with_context(
                query=question,
                n_results=n_results,
                context_chars=context_chars,
            )
            
            if not context:
                logger.warning("Не найдено релевантных фрагментов")
                return "Не найдено информации по вашему вопросу в базе знаний."
            
            # 2. Формируем промпт
            prompt = f"""
Контекст из документации:
{context}

Вопрос: {question}

Ответь на вопрос, используя только информацию из контекста. Если в контексте нет ответа, скажи об этом.
"""
            
            # 3. Отправляем в LLM
            answer = self.llm_client.chat(
                messages=[{"role": "user", "content": prompt}],
                system_prompt=Prompts.SYSTEM_PROMPT,
            )
            
            logger.info("Ответ сгенерирован", answer_length=len(answer))
            return answer

        except Exception as e:
            logger.error("Ошибка RAG запроса", error=str(e))
            raise

    def get_stats(self) -> Dict[str, Any]:
        """Возвращает статистику по коллекции."""
        return self.vector_store.get_collection_stats()

    def clear_collection(self) -> None:
        """Очищает коллекцию."""
        self.vector_store.clear_collection()
        logger.info("Коллекция очищена", collection=self.collection_name)