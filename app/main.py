"""
Главная страница приложения.
Подключен orchestrator из src.agent.orchestrator
"""
import streamlit as st
import asyncio
from pathlib import Path
import sys

# Добавляем корневую директорию проекта в sys.path
PROJECT_ROOT = Path(__file__).parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Импортируем оркестратор
from src.agent.orchestrator import AgentOrchestrator, TaskType

# Импортируем UI компоненты
sys.path.insert(0, str(Path(__file__).parent))
from components import status_badge

st.set_page_config(
    page_title="Анализ проектной документации",
    page_icon="🏗️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("🏗️ MVP: Анализ проектной документации")
st.caption("Система проверки заданий на проектирование")

# --- Инициализация оркестратора ---
@st.cache_resource
def get_orchestrator():
    """Создаёт единственную копию оркестратора для всего приложения."""
    return AgentOrchestrator()

orchestrator = get_orchestrator()

# Sidebar
with st.sidebar:
    st.header("🎯 Задачи")
    
    # Навигация по страницам
    st.page_link("main.py", label="Главная", icon="🏠")
    st.page_link("pages/1_Загрузка.py", label="Загрузка", icon="📤")
    st.page_link("pages/2_OCR.py", label="OCR", icon="🔍")
    st.page_link("pages/3_Проверка_ГОСТ.py", label="Проверка ГОСТ", icon="📋")
    st.page_link("pages/4_Сверка_ТУ.py", label="Сверка ТУ", icon="⚖️")
    st.page_link("pages/5_Поиск_решений.py", label="Поиск решений", icon="📊")
    
    st.divider()
    
    # Статус системы (реальный, из оркестратора)
    st.subheader("⌛ Статус системы")
    try:
        status = orchestrator.get_system_status()
        st.success(f"**Модель:** {status['llm_provider']} / {status['llm_model']}")
        st.success(f"**Векторная БД:** {status['rag_collection']} ({status['rag_stats'].get('count', 0)} документов)")
        
        tools_status = status['tools_initialized']
        tools_text = " | ".join([f"✅ {k}" if v else f"⏳ {k}" for k, v in tools_status.items()])
        st.info(f"**Tools:** {tools_text}")
    except Exception as e:
        st.error(f"Ошибка получения статуса: {e}")
    
    # Информация о сессии
    if "processed_documents" in st.session_state:
        st.success(f"📚 Обработано документов: {len(st.session_state.processed_documents)}")
    else:
        st.warning("📭 Документы не загружены")

# Основной контент
st.markdown("### 📖 Как это работает")

st.markdown("""
1. **📤 Загрузка документов**  
   Загрузите задания на проектирование, ТУ и другую документацию в форматах PDF, DOCX или TXT

2. **🔍 OCR и обработка**  
   Система автоматически распознает текст и разбивает документы на смысловые чанки

3. **📋 Проверка ГОСТ/НТД**  
   Автоматическая проверка ссылок на государственные стандарты на актуальность

4. **⚖️ Сверка с ТУ**  
   Сравнение требований технических условий с действующими ГОСТ

5. **📊 Поиск технических решений**  
   Интеллектуальный поиск аналогичных решений в базе знаний
""")

st.divider()

# --- Демонстрация работы инструмента (Quick Test) ---
st.subheader("🧪 Быстрая проверка текста")
st.markdown("Вставьте фрагмент текста с ссылками на ГОСТ для мгновенной проверки:")

sample_text = st.text_area(
    label="Текст документа",
    height=150,
    placeholder="Например: 'Проект выполнен согласно ГОСТ Р 50571.5.52-2011 и СП 256.1325800.2016...'",
    key="gost_check_input"
)

col_btn, col_space = st.columns([1, 5])
if col_btn.button("🔍 Проверить ГОСТ"):
    if sample_text:
        with st.spinner("Анализирую ссылки на нормативные документы..."):
            try:
                # Вызов инструмента через оркестратор (асинхронно)
                result = asyncio.run(
                    orchestrator.execute_task(
                        task_type=TaskType.GOST_VALIDATION,
                        document_text=sample_text,
                        document_name="Быстрая проверка"
                    )
                )
                
                if result.get("status") == "success":
                    st.session_state.last_gost_validation = result["report"]
                    st.success(f"Проверка завершена за {result.get('execution_time_ms', 0)} мс!")
                    st.rerun()
                else:
                    st.error(f"Ошибка: {result.get('error', 'Неизвестная ошибка')}")
                    
            except Exception as e:
                st.error(f"Произошла ошибка: {e}")

# --- Отображение результатов ---
st.divider()

if "last_gost_validation" in st.session_state:
    st.subheader("📋 Последний результат проверки ГОСТ")
    
    result = st.session_state.last_gost_validation
    
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Всего ссылок", result.get("total_references", 0))
    col2.metric("✅ Актуальные", result.get("active_count", 0))
    col3.metric("⚠️ Заменённые", result.get("replaced_count", 0))
    col4.metric("❌ Отменённые", result.get("cancelled_count", 0))
    
    with st.expander("📄 Подробный отчет и рекомендации"):
        refs = result.get("references", [])
        for ref in refs:
            status_icon = "✅" if ref['status'] == 'active' else ("⚠️" if ref['status'] == 'replaced' else "❌")
            st.markdown(f"**{status_icon} {ref['number']}**")
            st.caption(f"Статус: {ref['status']} | {ref.get('comment', '')}")
            if ref.get('replacement'):
                st.info(f"➡️ Замена: {ref['replacement']}")
            st.divider()
            
        recs = result.get("recommendations", [])
        if recs:
            st.markdown("**💡 Рекомендации:**")
            for rec in recs:
                st.warning(rec)

    if st.button("📊 Перейти к полному отчету"):
        st.switch_page("pages/3_Проверка_ГОСТ.py")
else:
    status_badge("info", "📭 Загрузите документы или используйте поле выше для проверки текста")

# Footer
st.divider()
st.markdown("""
<div style="text-align: center; color: gray; font-size: 0.9em;">
    <p>MVP системы анализа проектной документации | 2026</p>
</div>""", unsafe_allow_html=True)