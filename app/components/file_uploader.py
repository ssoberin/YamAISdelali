import streamlit as st
from typing import Optional
from pathlib import Path


def file_uploader(
    label: str,
    key: str,
    file_types: Optional[list[str]] = None,
    max_size_mb: int = 50,
    help_text: str = "",
) -> Optional[object]:
    """
    Компонент загрузки файлов с валидацией.
    
    Args:
        label: Текст метки
        key: Уникальный ключ для streamlit
        file_types: Разрешённые расширения
        max_size_mb: Максимальный размер файла в МБ
        help_text: Подсказка
    
    Returns:
        UploadedFile или None
    """
    uploaded_file = st.file_uploader(
        label=label,
        type=file_types,
        key=key,
        help=help_text,
    )

    if uploaded_file is not None:
        # Валидация размера
        size_mb = uploaded_file.size / (1024 * 1024)
        if size_mb > max_size_mb:
            st.error(
                f"? Файл **{uploaded_file.name}** превышает "
                f"лимит {max_size_mb} МБ (текущий размер: {size_mb:.2f} МБ)"
            )
            return None
        
        # Информация о файле
        st.success(
            f"? **{uploaded_file.name}** — {size_mb:.2f} МБ"
        )
        
        # Сохранение в session_state для доступа на других страницах
        if "uploaded_files" not in st.session_state:
            st.session_state.uploaded_files = {}
        st.session_state.uploaded_files[key] = uploaded_file

    return uploaded_file


def multi_file_uploader(
    label: str,
    key: str,
    file_types: Optional[list[str]] = None,
    max_size_mb: int = 50,
    max_files: int = 10,
) -> list:
    """Загрузка нескольких файлов одновременно."""
    uploaded_files = st.file_uploader(
        label=label,
        type=file_types,
        key=key,
        accept_multiple_files=True,
    )
    
    if uploaded_files:
        if len(uploaded_files) > max_files:
            st.error(f"Можно загрузить не более {max_files} файлов")
            return []
        
        valid_files = []
        for file in uploaded_files:
            size_mb = file.size / (1024 * 1024)
            if size_mb <= max_size_mb:
                valid_files.append(file)
                st.success(f"{file.name} — {size_mb:.2f} МБ")
            else:
                st.warning(f"{file.name} пропущен (превышен размер)")
        
        return valid_files
    
    return []