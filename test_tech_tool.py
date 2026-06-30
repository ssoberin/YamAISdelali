"""Тест Tech Solutions Search Tool."""

import asyncio
from pathlib import Path
from src.ingestion.pipeline import IngestionPipeline
from src.mcp_tools.tech_solutions_search_tool.tool import search_technical_solutions

async def test_tech_solutions_search():
    print("🔍 Тест Tech Solutions Search Tool...\n")
    
    # Шаг 1: Индексация проектной документации в RAG
    print("1️⃣ Индексация проектной документации...")
    
    pipeline = IngestionPipeline(collection_name="test_tech_solutions")
    pipeline.rag_pipeline.clear_collection()
    
    # Создаём тестовый файл проектной документации
    project_doc = Path("test_project_doc.txt")
    project_content = """
    ПРОЕКТНАЯ ДОКУМЕНТАЦИЯ ПОДСТАНЦИИ 110/10 кВ "Центральная"
    
    РАЗДЕЛ 1. ЭЛЕКТРИЧЕСКАЯ ЧАСТЬ
    
    1.1. Силовые трансформаторы
    Проектом предусматривается установка двух силовых трансформаторов 
    типа ТДН-40000/110 мощностью 40 МВА каждый. Трансформаторы 
    оснащены системой принудительного масляного охлаждения (Д).
    
    1.2. Схема электрических соединений
    На стороне 110 кВ применяется схема "две системы шин с обходной".
    На стороне 10 кВ — одиночная секционированная система шин.
    
    1.3. Автоматическое включение резерва (АВР)
    Предусмотрено устройство АВР на стороне 10 кВ с автоматическим 
    переключением на резервный трансформатор при отключении рабочего.
    Время переключения не более 0.5 секунды.
    
    1.4. Релейная защита и автоматика
    Применяется микропроцессорная релейная защита типа Siemens SIPROTEC 4.
    Предусмотрена функция АЧР (автоматическая частотная разгрузка).
    
    1.5. Заземление
    Заземляющее устройство выполнено в виде контура из стальной полосы 
    40x4 мм, проложенной по периметру подстанции. Сопротивление 
    заземляющего устройства не более 0.5 Ом.
    
    РАЗДЕЛ 2. СТРОИТЕЛЬНАЯ ЧАСТЬ
    
    2.1. Здание РУ-10 кВ
    Кирпичное здание размером 12x8 метров с железобетонными перекрытиями.
    
    2.2. Пожарная безопасность
    Предусмотрена система автоматического пожаротушения трансформаторов 
    с использованием водяного орошения. Установлены датчики дыма и тепла.
    """
    
    project_doc.write_text(project_content, encoding="utf-8")
    
    # Индексируем документ
    result = pipeline.process_file(
        file_path=project_doc,
        document_type="project_doc",
    )
    
    print(f"✅ Документ проиндексирован: {result['chunks_count']} чанков\n")
    
    # Шаг 2: Поиск технических решений
    print("2️⃣ Поиск технических решений...")
    
    assignment_text = """
    ЗАДАНИЕ НА ПРОЕКТИРОВАНИЕ
    
    1.1. Установить два силовых трансформатора мощностью 40 МВА каждый.
    1.2. Предусмотреть АВР на стороне 10 кВ.
    1.3. Обеспечить заземление согласно ПУЭ-7.
    1.4. Применить микропроцессорную релейную защиту.
    """
    
    tu_text = """
    ТЕХНИЧЕСКИЕ УСЛОВИЯ
    
    1. Категория надёжности: первая.
    2. Предусмотреть систему пожаротушения трансформаторов.
    """
    
    result = await search_technical_solutions(
        assignment_text=assignment_text,
        tu_text=tu_text,
        assignment_name="Задание ПС-110кВ",
        tu_name="ТУ на подключение",
    )
    
    print(f"\n✅ Статус: {result['status']}")
    
    if result["status"] == "success" and result.get("report"):
        report = result["report"]
        print(f"\n📊 Статистика:")
        print(f"   Всего требований: {report['total_requirements']}")
        print(f"   Найдено реализаций: {report['implemented_count']}")
        print(f"   Не найдено: {report['not_found_count']}")
        print(f"   Покрытие: {report['coverage_percentage']:.1f}%")
        print(f"   Средняя уверенность: {report['average_confidence']:.2f}")
        
        print(f"\n📋 Таблица перекрёстных ссылок:")
        print(report['cross_reference_table'])
        
        print(f"\n📝 Резюме:")
        print(result['summary'][:500])
    else:
        print(f"⚠️ Результат: {result.get('message', 'Неизвестная ошибка')}")
    
    # Очистка
    project_doc.unlink()
    pipeline.rag_pipeline.clear_collection()
    
    print("\n🎉 Тест завершён!")

if __name__ == "__main__":
    asyncio.run(test_tech_solutions_search())