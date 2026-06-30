"""
Страница загрузки документов.
TODO: Подключить IngestionPipeline из src.ingestion.pipeline
TODO: Подключить StatusTracker из src.ingestion.status_tracker
"""
import streamlit as st
from pathlib import Path
import sys

# Добавляем путь к компонентам
sys.path.insert(0, str(Path(__file__).parent.parent))
from components import file_uploader, multi_file_uploader, status_badge

st.set_page_config(
    page_title="Загрузка документов",
    page_icon="📤",
    layout="wide"
)

st.title("📤 Загрузка документов")
st.markdown("""
Загрузите проектные документы для последующего анализа:
- **Задания на проектирование**
- **Технические условия (ТУ)**
- **Техническую документацию**
""")

st.divider()

# Выбор режима загрузки
upload_mode = st.radio(
    "Режим загрузки:",
    ["Одиночная загрузка", "Массовая загрузка"],
    horizontal=True,
)

uploaded_files = []

if upload_mode == "Одиночная загрузка":
    col1, col2 = st.columns(2)
    
    with col1:
        file1 = file_uploader(
            label="📄 Первый документ",
            key="doc_file1",
            file_types=["pdf", "docx", "txt"],
            max_size_mb=50,
            help_text="Загрузите задание на проектирование"
        )
        if file1:
            uploaded_files.append(file1)
    
    with col2:
        file2 = file_uploader(
            label="📄 Второй документ",
            key="doc_file2",
            file_types=["pdf", "docx", "txt"],
            max_size_mb=50,
            help_text="Загрузите технические условия"
        )
        if file2:
            uploaded_files.append(file2)

else:
    uploaded_files = multi_file_uploader(
        label="📁 Загрузите несколько документов",
        key="multi_docs",
        file_types=["pdf", "docx", "txt"],
        max_size_mb=50,
        max_files=20,
    )

# Обработка загруженных файлов
if uploaded_files:
    st.divider()
    st.subheader("🔄 Обработка документов")
    
    process_button = st.button(
        "🚀 Запустить обработку",
        type="primary",
        use_container_width=True,
    )
    
    if process_button:
        # TODO: Инициализация трекера прогресса
        # from src.ingestion.status_tracker import StatusTracker
        # status_tracker = StatusTracker()
        
        progress_bar = st.progress(0)
        status_container = st.empty()
        
        try:
            # TODO: Инициализация пайплайна
            # from src.ingestion.pipeline import IngestionPipeline
            # from src.config import settings
            # 
            # pipeline = IngestionPipeline(
            #     vector_store_path=settings.vector_store_path,
            #     embeddings_model=settings.embeddings_model,
            # )
            
            for idx, uploaded_file in enumerate(uploaded_files, 1):
                status_container.markdown(f"### Обработка файла {idx}/{len(uploaded_files)}")
                status_container.markdown(f"**Файл:** {uploaded_file.name}")
                
                # Сохранение временного файла
                temp_path = Path("temp") / uploaded_file.name
                temp_path.parent.mkdir(exist_ok=True)
                
                with open(temp_path, "wb") as f:
                    f.write(uploaded_file.getvalue())
                
                # TODO: Запуск пайплайна обработки
                # with st.spinner("Выполнение OCR..."):
                #     status_tracker.update("ocr", "processing")
                #     progress_bar.progress(0.25)
                #     
                #     ocr_result = pipeline.run_ocr(str(temp_path))
                #     status_tracker.update("ocr", "success")
                #     progress_bar.progress(0.5)
                # 
                # with st.spinner("Разбиение на чанки..."):
                #     status_tracker.update("chunking", "processing")
                #     chunks = pipeline.chunk_document(ocr_result.text)
                #     status_tracker.update("chunking", "success")
                #     progress_bar.progress(0.75)
                # 
                # with st.spinner("Создание эмбеддингов и сохранение..."):
                #     status_tracker.update("embedding", "processing")
                #     pipeline.embed_and_store(chunks, document_id=uploaded_file.name)
                #     status_tracker.update("embedding", "success")
                #     progress_bar.progress(1.0)
                
                # ЗАГЛУШКА - эмуляция обработки
                with st.spinner("Обработка файла..."):
                    import time
                    time.sleep(2)  # эмуляция задержки
                    progress_bar.progress(1.0)
                    
                    # Эмуляция результата OCR
                    ocr_text = f"[Текст из файла {uploaded_file.name}]"
                    chunks_count = 5  # эмуляция
                
                # Сохранение в session_state
                if "processed_documents" not in st.session_state:
                    st.session_state.processed_documents = {}
                
                st.session_state.processed_documents[uploaded_file.name] = {
                    "path": str(temp_path),
                    "text": ocr_text,  # TODO: заменить на ocr_result.text
                    "chunks_count": chunks_count,  # TODO: заменить на len(chunks)
                    "status": "processed",
                }
                
                status_badge("success", f"✅ Файл {uploaded_file.name} успешно обработан")
                st.divider()
            
            # Финальный статус
            status_badge(
                "success",
                f"🎉 Все {len(uploaded_files)} файлов успешно обработаны!",
                icon="🎉"
            )
            
            # Очистка временных файлов
            for temp_path in [Path("temp") / f.name for f in uploaded_files]:
                if temp_path.exists():
                    temp_path.unlink()
        
        except Exception as e:
            status_badge("error", f"❌ Ошибка при обработке: {str(e)}")
            st.exception(e)
        
        finally:
            progress_bar.empty()
            status_container.empty()

# Отображение уже обработанных документов
if "processed_documents" in st.session_state and st.session_state.processed_documents:
    st.divider()
    st.subheader("📚 Обработанные документы")
    
    for doc_name, doc_info in st.session_state.processed_documents.items():
        with st.expander(f"📄 {doc_name}", expanded=False):
            st.write(f"**Статус:** {doc_info['status']}")
            st.write(f"**Чанков:** {doc_info['chunks_count']}")
            st.write(f"**Путь:** {doc_info['path']}")