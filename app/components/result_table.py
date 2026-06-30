"""
UI компоненты для отображения таблиц.
Без зависимостей от src.
"""
import streamlit as st
import pandas as pd
from typing import Optional


def result_table(
    data: list[dict],
    title: str = "Результаты",
    height: int = 400,
    download_filename: str = "results.csv",
) -> None:
    """
    Отображает таблицу результатов с возможностью экспорта.
    """
    if not data:
        st.info(" Нет данных для отображения")
        return
    
    df = pd.DataFrame(data)
    
    st.subheader(title)
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        height=height,
    )
    
    # Кнопка экспорта
    csv = df.to_csv(index=False, encoding="utf-8-sig")
    st.download_button(
        label="📥 Скачать CSV",
        data=csv,
        file_name=download_filename,
        mime="text/csv",
    )


def render_gost_table(references: list) -> None:
    """
    Специализированная таблица для результатов проверки ГОСТ.
    """
    if not references:
        st.info("📭 Ссылки на ГОСТ не найдены")
        return
    
    data = []
    for ref in references:
        data.append({
            "Номер": ref.get("gost_number", ""),
            "Название": ref.get("gost_name", ""),
            "Статус": ref.get("status", ""),
            "Замена": ref.get("replacement") or "—",
            "Действует с": ref.get("valid_from", ""),
            "Действует до": ref.get("valid_until") or "—",
        })
    
    df = pd.DataFrame(data)
    
    # Стилизация статусов
    def color_status(val):
        colors = {
            "active": "background-color: #d4edda; color: #155724",
            "replaced": "background-color: #fff3cd; color: #856404",
            "cancelled": "background-color: #f8d7da; color: #721c24",
            "unknown": "background-color: #e2e3e5; color: #383d41",
        }
        return colors.get(val.lower() if val else "", "")
    
    st.dataframe(
        df.style.map(color_status, subset=["Статус"]),
        use_container_width=True,
        height=400,
    )
    
    # Экспорт
    csv = df.to_csv(index=False, encoding="utf-8-sig")
    st.download_button(
        label="📥 Скачать результаты проверки ГОСТ",
        data=csv,
        file_name="gost_validation.csv",
        mime="text/csv",
    )


def render_comparison_table(comparison_result: dict) -> None:
    """
    Таблица для результатов сверки ТУ с ГОСТ.
    
    Args:
        comparison_result: Словарь с результатами сравнения
            {
                "differences": [
                    {
                        "parameter": "Название параметра",
                        "tu_value": "Значение в ТУ",
                        "gost_value": "Значение в ГОСТ",
                        "match": True/False,
                        "comment": "Комментарий"
                    }
                ]
            }
    """
    if not comparison_result or "differences" not in comparison_result:
        st.info("📭 Нет данных для сравнения")
        return
    
    differences = comparison_result["differences"]
    if not differences:
        st.info("📭 Различий не найдено")
        return
    
    data = []
    for item in differences:
        data.append({
            "Параметр": item.get("parameter", ""),
            "В ТУ": item.get("tu_value", ""),
            "В ГОСТ": item.get("gost_value", ""),
            "Статус": "✅ Соответствует" if item.get("match") else "❌ Не соответствует",
            "Комментарий": item.get("comment", ""),
        })
    
    df = pd.DataFrame(data)
    
    # Стилизация статусов
    def color_match(val):
        if "✅" in val:
            return "background-color: #d4edda; color: #155724"
        elif "❌" in val:
            return "background-color: #f8d7da; color: #721c24"
        return ""
    
    st.subheader("📊 Результаты сверки ТУ с ГОСТ")
    st.dataframe(
        df.style.applymap(color_match, subset=["Статус"]),
        use_container_width=True,
        height=400,
    )
    
    # Экспорт
    csv = df.to_csv(index=False, encoding="utf-8-sig")
    st.download_button(
        label="📥 Скачать результаты сверки",
        data=csv,
        file_name="tu_comparison.csv",
        mime="text/csv",
    )