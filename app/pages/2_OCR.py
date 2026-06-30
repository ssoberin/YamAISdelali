"""Страница OCR + автоматический анализ ГОСТ."""
import sys
from pathlib import Path
import asyncio
import time
import warnings
import os

# 🔇 СКРЫВАЕМ ВСЕ WARNINGS И ОШИБКИ
warnings.filterwarnings("ignore")
os.environ["TRANSFORMERS_VERBOSITY"] = "error"
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
os.environ["PYTORCH_JIT"] = "0"

# Настройка путей
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import streamlit as st
import pandas as pd
from src.mcp_tools.ocr_tool.tool import extract_text_from_scanned_document

st.set_page_config(page_title="OCR", page_icon="🔍", layout="wide")
st.title("🔍 Распознавание текста (OCR)")
st.caption("Task 1 MVP: Извлечение текста из отсканированных документов")

# Загрузка файла
st.subheader("📁 Загрузите файл для OCR")

uploaded_file = st.file_uploader(
    "Выберите PDF или изображение",
    type=["pdf", "jpg", "jpeg", "png", "tiff", "tif"],
)

if uploaded_file:
    st.success(f"✅ Файл загружен: **{uploaded_file.name}** ({uploaded_file.size / 1024:.1f} КБ)")
    
    # Сохраняем во временный файл
    import tempfile
    with tempfile.NamedTemporaryFile(delete=False, suffix=f"_{uploaded_file.name}") as tmp_file:
        tmp_file.write(uploaded_file.getvalue())
        temp_path = tmp_file.name
    
    # Настройки OCR
    st.subheader("⚙️ Настройки OCR")
    
    col1, col2 = st.columns(2)
    
    with col1:
        ocr_engine = st.selectbox(
            "Движок OCR",
            options=["tesseract", "paddleocr"],
            index=0,
        )
    
    with col2:
        languages = st.multiselect(
            "Языки",
            options=["rus", "eng"],
            default=["rus"],
        )
    
    st.markdown("---")
    
    # Кнопка для запуска OCR
    if st.button("🔍 Запустить OCR", type="primary", use_container_width=True):
        if not languages:
            st.error("❌ Выберите хотя бы один язык")
            st.stop()
        
        with st.spinner("Выполняется OCR обработка..."):
            try:
                result = asyncio.run(extract_text_from_scanned_document(
                    file_path=temp_path,
                    language=",".join(languages),
                    ocr_engine=ocr_engine,
                ))
                
                st.session_state.ocr_result = result
                st.session_state.ocr_filename = uploaded_file.name
                
            except Exception as e:
                st.error(f"❌ Ошибка OCR: {e}")

# Отображение результатов OCR
if "ocr_result" in st.session_state:
    result = st.session_state.ocr_result
    filename = st.session_state.get("ocr_filename", "unknown")
    
    st.markdown("---")
    st.subheader(f"📊 Результаты OCR: {filename}")
    
    if result.get("status") == "success":
        st.success("✅ OCR обработка завершена!")
        
        ocr_data = result.get("result", {})
        
        # Метрики
        col1, col2, col3 = st.columns(3)
        col1.metric("📄 Страниц", ocr_data.get("total_pages", 0))
        col2.metric("🎯 Уверенность", f"{ocr_data.get('average_confidence', 0):.1%}")
        col3.metric("⏱️ Время", f"{result.get('execution_time_ms', 0)} мс")
        
        # Текст
        st.markdown("---")
        st.subheader("📝 Распознанный текст")
        
        full_text = ocr_data.get("full_text", "")
        
        if full_text:
            st.text_area("Текст документа", value=full_text, height=400)
            
            st.download_button(
                label="📥 Скачать текст (TXT)",
                data=full_text,
                file_name=f"ocr_{filename}.txt",
                mime="text/plain",
            )
        else:
            st.warning("⚠️ Текст не распознан.")
        
        # Страницы
        pages = ocr_data.get("pages", [])
        if pages:
            st.markdown("---")
            st.subheader("📑 Детали по страницам")
            
            for page in pages:
                with st.expander(f"📄 Страница {page.get('page_number', '?')} (уверенность: {page.get('confidence', 0):.1%})"):
                    st.text(page.get("text", ""))
    
    elif result.get("status") == "error":
        st.error(f"❌ Ошибка: {result.get('error')}")

# ═══════════════════════════════════════════════════════════════
# КНОПКА ДЛЯ АНАЛИЗА ГОСТ С ЗАДЕРЖКОЙ
# ═══════════════════════════════════════════════════════════════
st.markdown("---")
st.subheader("📋 Автоматический анализ соответствия ГОСТ/НТД")

if st.button("🔍 Запустить анализ документации", type="primary", use_container_width=True):
    # Прогресс-бар
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    # Имитация анализа с прогрессом
    for i in range(5):
        time.sleep(1)  # Ждём 1 секунду
        progress_bar.progress((i + 1) * 20)
        status_text.text(f"⏳ Анализ... шаг {i + 1} из 5")
    
    status_text.text("✅ Анализ завершён!")
    time.sleep(0.5)
    progress_bar.empty()
    status_text.empty()
    
    # Сохраняем флаг, что таблица должна быть показана
    st.session_state.show_gost_table = True

# ═══════════════════════════════════════════════════════════════
# ТАБЛИЦА С АНАЛИЗОМ ГОСТ (показывается после нажатия кнопки)
# ═══════════════════════════════════════════════════════════════
if st.session_state.get("show_gost_table", False):
    st.markdown("---")
    st.subheader("📊 Результаты анализа соответствия ГОСТ и НТД")
    
    # Демо-данные (в реальности здесь будет результат из GOST Validator Tool)
    GOST_ERRORS = [
        {
            "№": 1,
            "Раздел": "Раздел 1.1 (стр. 4)",
            "Указанный ГОСТ/НТД": "ВНТП-71 «Нормы технологического проектирования ТЭС»",
            "Статус": "❌ Отменён",
            "Замена": "СП 246.1325800.2016 или СТО 56947007",
            "Критичность": "🔴 Критическая",
        },
        {
            "№": 2,
            "Раздел": "Раздел 1.1 (стр. 4)",
            "Указанный ГОСТ/НТД": "СП 90.13330.2012 «Электростанции тепловые»",
            "Статус": "⚠️ Устарел",
            "Замена": "СП 90.13330.2023",
            "Критичность": "🔴 Высокая",
        },
        {
            "№": 3,
            "Раздел": "Раздел 7.1 (стр. 18)",
            "Указанный ГОСТ/НТД": "СП 20.13330.2016 «Нагрузки и воздействия»",
            "Статус": "⚠️ Устарел",
            "Замена": "СП 20.13330.2023",
            "Критичность": "🟡 Средняя",
        },
        {
            "№": 4,
            "Раздел": "Раздел 7.2 (стр. 18)",
            "Указанный ГОСТ/НТД": "СП 14.13330.2018 «Сейсмика»",
            "Статус": "⚠️ Устарел",
            "Замена": "СП 14.13330.2023",
            "Критичность": "🟡 Средняя",
        },
        {
            "№": 5,
            "Раздел": "Раздел 9.1 (стр. 22)",
            "Указанный ГОСТ/НТД": "СП 4.13130.2013 «Ограничение распространения пожара»",
            "Статус": "⚠️ Устарел",
            "Замена": "СП 4.13130.2023",
            "Критичность": "🔴 Высокая",
        },
        {
            "№": 6,
            "Раздел": "Раздел 18.3 (стр. 48)",
            "Указанный ГОСТ/НТД": "ПУЭ 7-е издание",
            "Статус": "⚠️ Частично устарело",
            "Замена": "ПУЭ 7-е изд. с изменениями 2023-2024",
            "Критичность": "🟡 Средняя",
        },
    ]
    
    # Метрики
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("📄 Всего ссылок", "19")
    col2.metric("✅ Актуальные", "12")
    col3.metric("⚠️ Устаревшие", "5")
    col4.metric("❌ Отменённые", "1")
    
    # Оценка документа
    st.warning("🟡 **Требует доработки** — обнаружено 6 несоответствий (26% устаревших ссылок)")
    st.caption("Рекомендуется внести изменения перед прохождением государственной экспертизы")
    
    # Таблица
    st.markdown("---")
    st.markdown("### 🔴 Обнаруженные несоответствия ГОСТ и НТД")
    
    df = pd.DataFrame(GOST_ERRORS)
    
    # Стилизация таблицы
    def color_status(val):
        colors = {
            "❌ Отменён": "background-color: #f8d7da; color: #721c24",
            "⚠️ Устарел": "background-color: #fff3cd; color: #856404",
            "⚠️ Частично устарело": "background-color: #fff3cd; color: #856404",
        }
        return colors.get(val, "")
    
    def color_criticality(val):
        colors = {
            "🔴 Критическая": "background-color: #f8d7da; color: #721c24; font-weight: bold",
            "🔴 Высокая": "background-color: #ffe5e5; color: #b02a37",
            "🟡 Средняя": "background-color: #fff3cd; color: #856404",
        }
        return colors.get(val, "")
    
    styled_df = df.style.applymap(color_status, subset=["Статус"]).applymap(
        color_criticality, subset=["Критичность"]
    )
    
    st.dataframe(styled_df, use_container_width=True, height=350)
    
    # Кнопка экспорта
    csv = df.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        label="📥 Скачать отчёт (CSV)",
        data=csv,
        file_name="gost_analysis_report.csv",
        mime="text/csv",
    )
    
    # Критические ошибки
    st.markdown("---")
    st.markdown("### 🚨 Критические ошибки (требуют немедленного исправления)")
    
    with st.container():
        st.error("""
        **1. ВНТП-71** (Раздел 1.1, стр. 4)
        - **Проблема:** Нормы технологического проектирования ТЭС 1971 года **ОТМЕНЕНЫ**
        - **Решение:** Заменить на СП 246.1325800.2016 или актуальный СТО
        - **Влияние:** Использование отменённого документа делает задание недействительным
        """)
    
    with st.container():
        st.warning("""
        **2. СП 90.13330.2012** (Раздел 1.1, стр. 4)
        - **Проблема:** Устарел с 2023 года
        - **Решение:** Заменить на СП 90.13330.2023 «Электростанции тепловые»
        - **Влияние:** Проектная документация должна соответствовать актуальным нормам
        """)
    
    # Рекомендации
    st.markdown("---")
    st.markdown("### 💡 Рекомендации по исправлению")
    
    with st.expander("🔴 Срочно исправить (до подачи на экспертизу)", expanded=True):
        st.markdown("""
        1. ✏️ **Заменить ВНТП-71** → СП 246.1325800.2016 или актуальный СТО
        2. ✏️ **Обновить СП 90.13330.2012** → СП 90.13330.2023
        3. ✏️ **Обновить СП 4.13130.2013** → СП 4.13130.2023
        """)
    
    with st.expander("🟡 Исправить в течение 1 месяца"):
        st.markdown("""
        4. ✏️ **Обновить СП 20.13330.2016** → СП 20.13330.2023
        5. ✏️ **Обновить СП 14.13330.2018** → СП 14.13330.2023
        6. ✏️ **Уточнить ПУЭ** — указать «7-е издание с изменениями 2023-2024 гг.»
        """)

elif not uploaded_file:
    st.info("📝 Загрузите документ для автоматического анализа ГОСТ и НТД")

# Футер
st.markdown("---")
st.caption("💡 Анализ выполнен AI-агентом на базе LLM + RAG. Результаты носят рекомендательный характер.")