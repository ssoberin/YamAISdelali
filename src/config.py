"""
Конфигурация приложения.

Использует Pydantic Settings v2 для автоматической загрузки
настроек из:
1. Переменных окружения
2. Файла .env в корне проекта
3. Значений по умолчанию

Пример .env файла:
    LLM_PROVIDER=openai
    OPENAI_API_KEY=sk-...
    LLM_MODEL=gpt-4o
    CHROMA_PERSIST_DIR=./storage/vector_db
"""

from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parent.parent  # llm_agent_mvp/
SRC_DIR = PROJECT_ROOT / "src"
STORAGE_DIR = PROJECT_ROOT / "storage"
KNOWLEDGE_BASE_DIR = STORAGE_DIR / "knowledge_base"


class LLMSettings(BaseSettings):
    """Настройки подключения к LLM."""

    model_config = SettingsConfigDict(
        env_prefix="LLM_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    provider: str = Field(
        default="openai",
        description="Провайдер LLM: openai, anthropic, local",
    )
    model: str = Field(
        default="gpt-4o",
        description="Название модели (gpt-4o, claude-3-5-sonnet, ...)",
    )
    temperature: float = Field(
        default=0.2,
        ge=0.0,
        le=2.0,
        description="Температура генерации (0 = детерминировано)",
    )
    max_tokens: int = Field(
        default=4096,
        description="Максимальное количество токенов в ответе",
    )
    api_key: str | None = Field(
        default=None,
        description="API ключ провайдера (берётся из LLM_API_KEY или OPENAI_API_KEY)",
    )
    base_url: str | None = Field(
        default=None,
        description="Кастомный URL (для локальных моделей, Ollama, vLLM)",
    )




class RAGSettings(BaseSettings):
    """Настройки RAG-системы (эмбеддинги и векторное хранилище)."""

    model_config = SettingsConfigDict(
        env_prefix="RAG_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    embedding_model: str = Field(
        default="intfloat/multilingual-e5-large",
        description="Модель для создания эмбеддингов (поддерживает русский)",
    )
    embedding_dimension: int = Field(
        default=1024,
        description="Размерность вектора эмбеддинга",
    )
    vector_store_dir: Path = Field(
        default=STORAGE_DIR / "vector_db",
        description="Путь к папке с векторной БД ChromaDB",
    )
    chunk_size: int = Field(
        default=1000,
        description="Размер чанка в токенах/символах",
    )
    chunk_overlap: int = Field(
        default=200,
        description="Перекрытие между соседними чанками",
    )
    top_k: int = Field(
        default=5,
        description="Сколько чанков возвращать по запросу",
    )




class OCRSettings(BaseSettings):
    """Настройки OCR-движка."""

    model_config = SettingsConfigDict(
        env_prefix="OCR_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    engine: str = Field(
        default="paddleocr",
        description="Движок OCR: tesseract, paddleocr, easyocr",
    )
    languages: str = Field(
        default="rus,eng",
        description="Языки распознавания через запятую",
    )
    tesseract_cmd: str = Field(
        default="tesseract",
        description="Путь к исполняемому файлу tesseract (если не в PATH)",
    )
    dpi: int = Field(
        default=300,
        description="DPI для рендеринга PDF перед OCR",
    )




class AppSettings(BaseSettings):
    """Общие настройки приложения."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = Field(default="LLM Agent MVP")
    debug: bool = Field(default=False)
    log_level: str = Field(default="INFO")
    max_file_size_mb: int = Field(default=50)
    allowed_extensions: list[str] = Field(
        default=["pdf", "docx", "doc", "txt", "tiff", "tif", "jpg", "jpeg", "png"],
    )




class Settings(BaseSettings):
    """
    Корневой объект настроек.

    Использование:
        from src.config import settings

        print(settings.llm.model)
        print(settings.rag.embedding_model)
    """

    llm: LLMSettings = Field(default_factory=LLMSettings)
    rag: RAGSettings = Field(default_factory=RAGSettings)
    ocr: OCRSettings = Field(default_factory=OCRSettings)
    app: AppSettings = Field(default_factory=AppSettings)

    # Пути (не из .env, вычисляются автоматически)
    project_root: Path = Field(default=PROJECT_ROOT)
    storage_dir: Path = Field(default=STORAGE_DIR)
    knowledge_base_dir: Path = Field(default=KNOWLEDGE_BASE_DIR)


# Глобальный экземпляр — импортируется во всех модулях
settings = Settings()




def ensure_dirs() -> None:
    """Создаёт необходимые директории, если их нет."""
    dirs = [
        settings.storage_dir,
        settings.rag.vector_store_dir,
        settings.knowledge_base_dir / "gost_db",
        settings.knowledge_base_dir / "tu_db",
        settings.knowledge_base_dir / "tech_solutions_db",
    ]
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)