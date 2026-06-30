"""
Страница сверки ТУ с ГОСТ.
TODO: Подключить TCComparisonTool из src.mcp_tools.tc_comparison_tool
"""
import streamlit as st
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from components import file_uploader, status_badge, render_comparison_table

st.set_page_config(page_title="Сверка ТУ", page_icon="⚖️", layout="wide")

st.title("⚖️ Сверка технических условий с ГОСТ")
st.markdown("Сравнение требований ТУ с действующими государственными стандартами.")

st.divider()

# TODO: Подключить comparator из src.mcp_tools.tc_comparison_tool
# from src.mcp_tools.tc_comparison_tool.tool import TCComparisonTool

if st.button("️Выполнить сверку", type="primary"):
    with st.spinner("Сравнение ТУ с ГОСТ..."):
        import time
        time.sleep(2)  # заглушка
        
        # Эмуляция результата
        comparison_result = {
            "differences": [
                {
                    "parameter": "Прочность материала",
                    "tu_value": "≥ 500 МПа",
                    "gost_value": "≥ 450 МПа",
                    "match": True,
                    "comment": "Соответствует"
                },
                {
                    "parameter": "Температура эксплуатации",
                    "tu_value": "-40°C до +60°C",
                    "gost_value": "-30°C до +50°C",
                    "match": False,
                    "comment": "ТУ превышает требования ГОСТ"
                }
            ]
        }
        
        render_comparison_table(comparison_result)
        status_badge("success", "✅ Сверка завершена (заглушка)")
