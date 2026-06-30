import streamlit as st
from typing import Any
from datetime import datetime


def init_session_state(key: str, default_value: Any) -> None:
    """Инициализирует переменную session_state, если она не существует."""
    if key not in st.session_state:
        st.session_state[key] = default_value


def clear_session_state(keys: list[str] | None = None) -> None:
    """
    Очищает указанные ключи из session_state.
    Если keys=None, очищает всё.
    """
    if keys is None:
        st.session_state.clear()
    else:
        for key in keys:
            if key in st.session_state:
                del st.session_state[key]


def format_file_size(size_bytes: int) -> str:
    """Форматирует размер файла в человекочитаемый вид."""
    for unit in ["B", "KB", "MB", "GB"]:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} TB"


def format_datetime(dt: datetime | None) -> str:
    """Форматирует datetime в строку."""
    if dt is None:
        return "—"
    return dt.strftime("%d.%m.%Y %H:%M")


def get_timestamp() -> str:
    """Возвращает текущую метку времени в формате строки."""
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def cache_document_data(doc_id: str, data: dict) -> None:
    """Кэширует данные документа в session_state."""
    if "document_cache" not in st.session_state:
        st.session_state.document_cache = {}
    
    st.session_state.document_cache[doc_id] = {
        "data": data,
        "timestamp": datetime.now(),
    }


def get_cached_document_data(doc_id: str, max_age_minutes: int = 60) -> dict | None:
    """
    Получает кэшированные данные документа.
    Возвращает None, если кэш устарел или не найден.
    """
    if "document_cache" not in st.session_state:
        return None
    
    cache = st.session_state.document_cache.get(doc_id)
    if not cache:
        return None
    
    # Проверка актуальности кэша
    age = (datetime.now() - cache["timestamp"]).total_seconds() / 60
    if age > max_age_minutes:
        del st.session_state.document_cache[doc_id]
        return None
    
    return cache["data"]
