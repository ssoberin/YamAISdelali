"""Полный интеграционный тест RAG системы."""

from pathlib import Path
from src.rag.rag_pipeline import RAGPipeline
from src.agent.llm_client import LLMClient

def test_full_rag_pipeline():
    print("🚀 Запуск полного теста RAG...\n")
    
    # 1. Инициализация
    print("1️⃣ Инициализация RAG пайплайна...")
    llm_client = LLMClient()
    rag = RAGPipeline(collection_name="test_rag", llm_client=llm_client)
    rag.clear_collection()  # Очищаем перед тестом
    print("✅ Пайплайн готов\n")
    
    # 2. Индексация тестовых документов
    print("2️⃣ Индексация тестовых документов...")
    
    doc1 = """
    Задание на проектирование подстанции 110/10 кВ.
    1. Установить два трансформатора мощностью 40 МВА каждый.
    2. Предусмотреть автоматическое включение резерва (АВР) на стороне 10 кВ.
    3. Обеспечить заземление согласно ПУЭ.
    4. Предусмотреть систему охлаждения трансформаторов.
    """
    
    doc2 = """
    Технические условия на подключение к электрическим сетям.
    1. Точка подключения: ПС-110 кВ "Центральная".
    2. Категория надёжности: первая.
    3. Максимальная мощность: 80 МВА.
    4. Требования к релейной защите: микропроцессорная защита с резервированием.
    """
    
    chunks1 = rag.ingest_text(doc1, metadata={"type": "assignment", "source": "test1.txt"}, document_id="doc1")
    chunks2 = rag.ingest_text(doc2, metadata={"type": "tu", "source": "test2.txt"}, document_id="doc2")
    
    print(f"✅ Документ 1: {chunks1} чанков")
    print(f"✅ Документ 2: {chunks2} чанков\n")
    
    # 3. Статистика
    print("3️⃣ Статистика коллекции...")
    stats = rag.get_stats()
    print(f"✅ Всего документов в коллекции: {stats['count']}\n")
    
    # 4. Поиск
    print("4️⃣ Тест поиска...")
    
    query1 = "Какая мощность трансформаторов?"
    results1 = rag.search(query1, n_results=3)
    print(f"✅ Запрос: '{query1}'")
    print(f"   Найдено: {len(results1)} результатов")
    if results1:
        print(f"   Лучший результат (score={results1[0].score:.2f}): {results1[0].text[:100]}...\n")
    
    query2 = "Требования к заземлению"
    results2 = rag.search(query2, n_results=3)
    print(f"✅ Запрос: '{query2}'")
    print(f"   Найдено: {len(results2)} результатов")
    if results2:
        print(f"   Лучший результат (score={results2[0].score:.2f}): {results2[0].text[:100]}...\n")
    
    # 5. Вопрос-ответ
    print("5️⃣ Тест вопрос-ответ...")
    
    question = "Какие требования к мощности и надёжности?"
    print(f"Вопрос: {question}")
    
    try:
        answer = rag.query(question, n_results=3)
        print(f"\n✅ Ответ LLM:\n{answer}\n")
    except Exception as e:
        print(f"\n⚠️ Ошибка LLM (возможно, нет API ключа): {e}\n")
    
    # 6. Очистка
    print("6️⃣ Очистка...")
    rag.clear_collection()
    print("✅ Коллекция очищена\n")
    
    print("🎉 Полный тест RAG завершён!")

if __name__ == "__main__":
    test_full_rag_pipeline()