import streamlit as st
from pathlib import Path
import base64


def document_viewer(file_path: str, file_type: str = "pdf") -> None:
    """
    Просмотрщик документов.
    
    Args:
        file_path: Путь к файлу или URL
        file_type: Тип файла (pdf/image/text)
    """
    if file_type == "pdf":
        view_pdf(file_path)
    elif file_type in ["png", "jpg", "jpeg"]:
        view_image(file_path)
    elif file_type == "text":
        view_text(file_path)


def view_pdf(file_path: str) -> None:
    """Отображает PDF документ."""
    try:
        # Если файл существует локально
        if Path(file_path).exists():
            with open(file_path, "rb") as f:
                base64_pdf = base64.b64encode(f.read()).decode("utf-8")
                pdf_display = f"""
                <embed
                    src="data:application/pdf;base64,{base64_pdf}"
                    width="100%"
                    height="600"
                    type="application/pdf"
                />
                """
                st.markdown(pdf_display, unsafe_allow_html=True)
        else:
            st.error("?? Файл не найден")
    except Exception as e:
        st.error(f"Ошибка при отображении PDF: {e}")


def view_image(file_path: str) -> None:
    """Отображает изображение."""
    try:
        if Path(file_path).exists():
            st.image(file_path, use_container_width=True)
        else:
            st.error("??? Изображение не найдено")
    except Exception as e:
        st.error(f"Ошибка при отображении изображения: {e}")


def view_text(file_path: str, max_lines: int = 100) -> None:
    """Отображает текстовый файл."""
    try:
        if Path(file_path).exists():
            with open(file_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
                text_content = "".join(lines[:max_lines])
                
                st.text_area(
                    "Содержимое файла",
                    value=text_content,
                    height=400,
                    disabled=True,
                )
                
                if len(lines) > max_lines:
                    st.info(f"Показаны первые {max_lines} строк из {len(lines)}")
        else:
            st.error("?? Файл не найден")
    except Exception as e:
        st.error(f"Ошибка при чтении файла: {e}")


def extracted_text_viewer(text: str, title: str = "Извлечённый текст") -> None:
    """Отображает извлечённый текст с возможностью копирования."""
    st.subheader(title)
    st.text_area(
        "Текст документа",
        value=text,
        height=400,
        disabled=True,
    )
    
    # Кнопка копирования
    st.download_button(
        label="?? Скопировать текст",
        data=text,
        file_name="extracted_text.txt",
        mime="text/plain",
    )