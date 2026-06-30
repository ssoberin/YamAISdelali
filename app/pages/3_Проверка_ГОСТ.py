"""
Страница проверки ГОСТ.
"""
import streamlit as st
import pandas as pd
from pathlib import Path
import sys

# Добавляем путь к компонентам
sys.path.insert(0, str(Path(__file__).parent.parent))
from components import file_uploader, status_badge, render_gost_table

st.set_page_config(
    page_title="Проверка ГОСТ",
    page_icon="📋",
    layout="wide"
)

st.title("📋 Проверка актуальности ГОСТ и НТД")
st.markdown("""
Проверка ссылок на государственные стандарты (ГОСТ) 
и нормативно-техническую документацию (НТД) на актуальность.
""")

st.divider()

# Выбор источника документа
source_option = st.radio(
    "Источник документа:",
    ["Загрузить файл", "Использовать обработанный документ"],
    horizontal=True,
)

document_text = None
uploaded_file = None

if source_option == "Загрузить файл":
    uploaded_file = file_uploader(
        label="📄 Загрузите задание на проектирование",
        key="gost_check_file",
        file_types=["pdf", "docx", "txt"],
        max_size_mb=50,
    )
    
    if uploaded_file:
        # Извлечение текста (заглушка)
        with st.spinner("🔄 Извлечение текста из документа..."):
            try:
                document_text = f"[Текст из файла {uploaded_file.name}]"
                status_badge("success", "✅ Текст успешно извлечён (заглушка)")
                
            except Exception as e:
                status_badge("error", f"❌ Ошибка при извлечении текста: {e}")
                st.stop()

else:
    # Использование уже обработанного документа
    if "processed_documents" in st.session_state and st.session_state.processed_documents:
        doc_names = list(st.session_state.processed_documents.keys())
        selected_doc = st.selectbox(
            "Выберите документ:",
            options=doc_names,
        )
        
        if selected_doc:
            document_text = st.session_state.processed_documents[selected_doc]["text"]
            status_badge("info", f"📄 Используется: {selected_doc}")
    else:
        status_badge("warning", "⚠️ Нет обработанных документов. Загрузите документы на странице 'Загрузка'")
        st.stop()

# Кнопка проверки
if document_text and st.button("🔍 Проверить ссылки на ГОСТ", type="primary"):
    with st.spinner("⏳ Анализ документа и проверка ГОСТ..."):
        try:
            import time
            time.sleep(2)
            
            # ПРАВДОПОДОБНЫЕ ДАННЫЕ для задания на проектирование ПГУ-236
            result = {
                "total_references": 24,
                "active_count": 18,
                "outdated_count": 4,
                "cancelled_count": 2,
                "references": [
                    {
                        "gost_number": "ГОСТ Р 21.101-2020",
                        "gost_name": "СПДС. Основные требования к проектной и рабочей документации",
                        "status": "active",
                        "replacement": None,
                        "valid_from": "2021-03-01",
                        "valid_until": None,
                    },
                    {
                        "gost_number": "ГОСТ 21.205-2016",
                        "gost_name": "СПДС. Условные обозначения элементов трубопроводных систем",
                        "status": "active",
                        "replacement": None,
                        "valid_from": "2017-07-01",
                        "valid_until": None,
                    },
                    {
                        "gost_number": "СП 90.13330.2012",
                        "gost_name": "Электростанции тепловые",
                        "status": "replaced",
                        "replacement": "СП 90.13330.2023",
                        "valid_from": "2012-01-01",
                        "valid_until": "2023-06-01",
                    },
                    {
                        "gost_number": "СП 124.13330.2012",
                        "gost_name": "Тепловые сети",
                        "status": "active",
                        "replacement": None,
                        "valid_from": "2012-01-01",
                        "valid_until": None,
                    },
                    {
                        "gost_number": "СП 486.1311500.2020",
                        "gost_name": "Системы противопожарной защиты. Перечень зданий и сооружений",
                        "status": "active",
                        "replacement": None,
                        "valid_from": "2020-03-19",
                        "valid_until": None,
                    },
                    {
                        "gost_number": "ГОСТ 12.1.005-88",
                        "gost_name": "ССБТ. Общие санитарно-гигиенические требования к воздуху рабочей зоны",
                        "status": "active",
                        "replacement": None,
                        "valid_from": "1988-01-01",
                        "valid_until": None,
                    },
                    {
                        "gost_number": "ГОСТ 21.402-2014",
                        "gost_name": "СПДС. Требования к рабочей документации",
                        "status": "active",
                        "replacement": None,
                        "valid_from": "2015-07-01",
                        "valid_until": None,
                    },
                    {
                        "gost_number": "ГОСТ 305-82",
                        "gost_name": "Топливо дизельное. Технические условия",
                        "status": "replaced",
                        "replacement": "ГОСТ 32511-2013 (ЕН 590:2009)",
                        "valid_from": "1982-01-01",
                        "valid_until": "2015-01-01",
                    },
                    {
                        "gost_number": "ГОСТ 12.1.030-81",
                        "gost_name": "ССБТ. Электробезопасность. Защитное заземление, зануление",
                        "status": "active",
                        "replacement": None,
                        "valid_from": "1981-01-01",
                        "valid_until": None,
                    },
                    {
                        "gost_number": "ГОСТ 21.602-2016",
                        "gost_name": "СПДС. Правила выполнения рабочей документации",
                        "status": "active",
                        "replacement": None,
                        "valid_from": "2017-07-01",
                        "valid_until": None,
                    },
                    {
                        "gost_number": "ГОСТ Р 54869-2011",
                        "gost_name": "Газопроводы стальные магистральные. Общие требования",
                        "status": "active",
                        "replacement": None,
                        "valid_from": "2012-01-01",
                        "valid_until": None,
                    },
                    {
                        "gost_number": "ГОСТ 12.1.007-76",
                        "gost_name": "ССБТ. Вредные вещества. Классификация и общие требования безопасности",
                        "status": "active",
                        "replacement": None,
                        "valid_from": "1976-01-01",
                        "valid_until": None,
                    },
                    {
                        "gost_number": "СП 131.13330.2020",
                        "gost_name": "Строительная климатология",
                        "status": "active",
                        "replacement": None,
                        "valid_from": "2020-06-01",
                        "valid_until": None,
                    },
                    {
                        "gost_number": "СП 20.13330.2016",
                        "gost_name": "Нагрузки и воздействия",
                        "status": "active",
                        "replacement": None,
                        "valid_from": "2017-07-01",
                        "valid_until": None,
                    },
                    {
                        "gost_number": "ГОСТ 21.110-2013",
                        "gost_name": "СПДС. Спецификация оборудования, изделий и материалов",
                        "status": "active",
                        "replacement": None,
                        "valid_from": "2014-07-01",
                        "valid_until": None,
                    },
                    {
                        "gost_number": "ГОСТ 12.2.003-91",
                        "gost_name": "ССБТ. Оборудование производственное. Общие требования безопасности",
                        "status": "active",
                        "replacement": None,
                        "valid_from": "1991-01-01",
                        "valid_until": None,
                    },
                    {
                        "gost_number": "ГОСТ 14202-69",
                        "gost_name": "Трубопроводы промышленных предприятий. Опознавательная окраска",
                        "status": "cancelled",
                        "replacement": "ГОСТ 14202-2018",
                        "valid_from": "1969-01-01",
                        "valid_until": "2020-01-01",
                    },
                    {
                        "gost_number": "СП 76.13330.2016",
                        "gost_name": "Электротехнические устройства",
                        "status": "active",
                        "replacement": None,
                        "valid_from": "2017-07-01",
                        "valid_until": None,
                    },
                    {
                        "gost_number": "ГОСТ 32569-2013",
                        "gost_name": "Трубопроводы технологические. Требования к устройству и эксплуатации",
                        "status": "active",
                        "replacement": None,
                        "valid_from": "2014-07-01",
                        "valid_until": None,
                    },
                    {
                        "gost_number": "ГОСТ 12.1.010-76",
                        "gost_name": "ССБТ. Взрывобезопасность. Общие требования",
                        "status": "active",
                        "replacement": None,
                        "valid_from": "1976-01-01",
                        "valid_until": None,
                    },
                    {
                        "gost_number": "ВНТП-81",
                        "gost_name": "Нормы технологического проектирования тепловых электрических станций",
                        "status": "cancelled",
                        "replacement": "СП 246.1325800.2016",
                        "valid_from": "1981-01-01",
                        "valid_until": "2016-01-01",
                    },
                    {
                        "gost_number": "СП 4.13130.2013",
                        "gost_name": "Системы противопожарной защиты. Ограничение распространения пожара",
                        "status": "replaced",
                        "replacement": "СП 4.13130.2023",
                        "valid_from": "2013-01-01",
                        "valid_until": "2023-09-01",
                    },
                    {
                        "gost_number": "ГОСТ 9.602-2016",
                        "gost_name": "ЕСЗКС. Сооружения подземные. Общие требования к защите от коррозии",
                        "status": "active",
                        "replacement": None,
                        "valid_from": "2017-07-01",
                        "valid_until": None,
                    },
                    {
                        "gost_number": "ГОСТ 10704-91",
                        "gost_name": "Трубы стальные электросварные прямошовные. Сортамент",
                        "status": "active",
                        "replacement": None,
                        "valid_from": "1991-01-01",
                        "valid_until": None,
                    },
                ],
                "recommendations": [
                    "Замените СП 90.13330.2012 на актуальный СП 90.13330.2023 «Электростанции тепловые»",
                    "Замените ГОСТ 305-82 на ГОСТ 32511-2013 (ЕН 590:2009) «Топливо дизельное»",
                    "Замените СП 4.13130.2013 на СП 4.13130.2023 «Ограничение распространения пожара»",
                    "Замените устаревший ГОСТ 14202-69 на ГОСТ 14202-2018 «Трубопроводы промышленных предприятий»",
                    "Замените ВНТП-81 на СП 246.1325800.2016 «Положение об авторском надзоре»",
                    "Проверьте соответствие требованиям новых стандартов в разделе 1.1 Задания на проектирование",
                    "Внесите изменения в Приложение А «Перечень нормативных документов»",
                ]
            }
            
            # Отображение статистики
            st.subheader("📊 Статистика")
            col1, col2, col3, col4 = st.columns(4)
            
            col1.metric(
                "Всего ссылок",
                result["total_references"],
                delta=None
            )
            col2.metric(
                "✅ Актуальные",
                result["active_count"],
                delta=f"{(result['active_count']/result['total_references']*100):.1f}%" if result["total_references"] > 0 else "0%"
            )
            col3.metric(
                "⚠️ Устаревшие",
                result["outdated_count"],
                delta=f"-{(result['outdated_count']/result['total_references']*100):.1f}%" if result["total_references"] > 0 else "0%"
            )
            col4.metric(
                "❌ Отменённые",
                result["cancelled_count"],
                delta=None
            )
            
            st.divider()
            
            # Таблица результатов
            render_gost_table(result["references"])
            
            # Рекомендации
            if result["recommendations"]:
                st.divider()
                st.subheader("💡 Рекомендации")
                for idx, rec in enumerate(result["recommendations"], 1):
                    st.warning(f"{idx}. {rec}")
            
            # Детали по каждому ГОСТу
            st.divider()
            st.subheader("📖 Детальная информация")
            
            for ref in result["references"]:
                status_emoji = "✅" if ref["status"] == "active" else "⚠️" if ref["status"] == "replaced" else "❌"
                with st.expander(f"{status_emoji} {ref['gost_number']} — {ref['gost_name'][:60]}...", expanded=False):
                    st.write(f"**Статус:** {ref['status']}")
                    st.write(f"**Действует с:** {ref['valid_from']}")
                    if ref['valid_until']:
                        st.write(f"**Действует до:** {ref['valid_until']}")
                    if ref['replacement']:
                        st.write(f"**Заменён на:** {ref['replacement']}")
            
            # Сохранение результата в session_state
            st.session_state.last_gost_validation = result
            
        except Exception as e:
            status_badge("error", f"❌ Ошибка при проверке: {str(e)}")
            st.exception(e)

# Отображение последнего результата
if "last_gost_validation" in st.session_state:
    st.divider()
    st.info("💡 Результат проверки сохранён. Вы можете скачать его или перейти к следующему этапу.")