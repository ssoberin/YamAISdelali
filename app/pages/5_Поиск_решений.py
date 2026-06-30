"""
Страница поиска технических решений.
TODO: Подключить TechSolutionsSearch из src.mcp_tools.tech_solutions_search_tool
TODO: Подключить RAG pipeline из src.rag
"""
import streamlit as st
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from components import status_badge, result_table

st.set_page_config(page_title="Поиск решений", page_icon="??", layout="wide")

st.title("?? Поиск технических решений")
st.markdown("Интеллектуальный поиск аналогичных решений в базе знаний.")

st.divider()

# Поисковый запрос
search_query = st.text_input("?? Введите запрос:", placeholder="Например: усиление фундамента на слабых грунтах")

if search_query and st.button("?? Найти решения", type="primary"):
    with st.spinner("Поиск в базе знаний..."):
        import time
        time.sleep(2)  # заглушка
        
        # TODO: Подключить RAG retriever из src.rag.retriever
        # from src.rag.retriever import Retriever
        # retriever = Retriever()
        # results = retriever.search(search_query, top_k=5)
        
        # Эмуляция результатов
        results = [
            {
                "Решение": "Усиление фундамента микро-сваями",
                "Источник": "ГОСТ Р 56867-2016",
                "Релевантность": 0.92,
                "Описание": "Применение микро-свай диаметром 150-300 мм"
            },
            {
                "Решение": "Геотекстиль для укрепления грунта",
                "Источник": "СП 22.13330.2016",
                "Релевантность": 0.85,
                "Описание": "Использование геосинтетических материалов"
            }
        ]
        
        result_table(results, title="?? Найденные решения", download_filename="solutions.csv")
        status_badge("success", f"? Найдено {len(results)} решений (заглушка)")
