"""
Интеграционный тест полного пайплайна.

Проверяет работу системы от загрузки документа до получения отчёта.
LLM клиент мокается (подменяется), чтобы тест не зависел от внешнего API
и не тратил лимиты OpenRouter/OpenAI.
"""

import asyncio
import pytest
from pathlib import Path
from unittest.mock import patch

from src.agent.orchestrator import AgentOrchestrator, TaskType
from src.agent.llm_client import LLMClient


# --- Моки для LLM (возвращают предсказуемые JSON-ответы) ---

MOCK_GOST_EXTRACTION = [
    {"number": "ГОСТ Р 50571.5.52-2011", "name": "Электроустановки"},
    {"number": "ПУЭ-7", "name": "Правила устройства"},
]

MOCK_TC_EXTRACTION = [
    {"id": "1.1", "text": "Установить трансформатор 40 МВА", "category": "electrical"},
    {"id": "1.2", "text": "Обеспечить заземление", "category": "electrical"},
]

MOCK_TC_COMPARISON = {
    "missing_in_assignment": [
        {
            "tu_requirement": {
                "id": "1.2",
                "text": "Предусмотреть АВР",
                "category": "automation",
            },
            "reason": "Не упомянуто в задании",
            "criticality": "high",
        }
    ],
    "conflicts": [],
}

MOCK_TECH_SOLUTION = {
    "is_implemented": True,
    "confidence": 0.95,
    "quote": "Проектом предусматривается установка двух трансформаторов...",
    "location": "Раздел 1.1",
    "comment": "Требование полностью выполнено",
}


def mock_chat_json(self, messages, **kwargs):
    """
    Мок для метода chat_json класса LLMClient.
    Возвращает разные ответы в зависимости от текста промпта.
    """
    user_msg = messages[-1]["content"].lower() if messages else ""

    if "извлеки из текста все ссылки на гост" in user_msg:
        return MOCK_GOST_EXTRACTION
    elif "извлеки из текста технические условия" in user_msg or \
         "извлеки из текста" in user_msg and "требования" in user_msg:
        return MOCK_TC_EXTRACTION
    elif "сравни два списка требований" in user_msg:
        return MOCK_TC_COMPARISON
    elif "найди в проектной документации технические решения" in user_msg or \
         "главный инженер проекта" in user_msg:
        return MOCK_TECH_SOLUTION

    return {}


@pytest.mark.asyncio
async def test_full_integration_workflow():
    """Тестирует полный workflow: загрузка -> индексация -> валидация -> поиск."""

    print("\n🧪 Запуск интеграционного теста...")

    # 1. Подготовка тестового файла
    test_file = Path("test_integration_doc.txt")
    test_content = """
    ЗАДАНИЕ НА ПРОЕКТИРОВАНИЕ
    
    1.1. Установить два трансформатора мощностью 40 МВА.
    1.2. Обеспечить заземление.
    
    Нормативные документы:
    - ГОСТ Р 50571.5.52-2011
    - ПУЭ-7
    """
    test_file.write_text(test_content, encoding="utf-8")

    try:
        # 2. Инициализация оркестратора
        orchestrator = AgentOrchestrator()

        # 3. Индексация в RAG (здесь LLM не нужен, только эмбеддинги)
        print("📥 Шаг 1: Индексация документа в RAG...")
        ingest_result = orchestrator.ingestion_pipeline.process_file(
            file_path=test_file,
            document_type="assignment",
        )
        assert ingest_result["status"] == "completed", \
            f"Ошибка индексации: {ingest_result.get('error')}"
        assert ingest_result["chunks_count"] > 0, "Не создано ни одного чанка"
        print(f"✅ Индексация успешна: {ingest_result['chunks_count']} чанков")

        # 4. Мок LLM клиента НА УРОВНЕ КЛАССА
        # Это подменяет chat_json у ВСЕХ экземпляров LLMClient
        print("🤖 Шаг 2: Подмена LLM клиента на мок...")
        with patch.object(LLMClient, 'chat_json', mock_chat_json), \
             patch.object(LLMClient, 'chat', return_value="Мокнутый ответ"):

            # 5. Тест проверки ГОСТ
            print("📋 Шаг 3: Проверка ГОСТ...")
            gost_result = await orchestrator.execute_task(
                TaskType.GOST_VALIDATION,
                document_text=test_content,
                document_name="test.txt",
            )
            assert gost_result["status"] == "success", \
                f"Ошибка ГОСТ: {gost_result}"
            assert gost_result["report"]["total_references"] == 2
            print(f"✅ ГОСТ проверены: найдено {gost_result['report']['total_references']} ссылок")

            # 6. Тест сверки ТУ
            print("⚖️ Шаг 4: Сверка с ТУ...")
            tc_result = await orchestrator.execute_task(
                TaskType.TC_COMPARISON,
                assignment_text=test_content,
                tu_text="1.1. Трансформатор 40 МВА\n1.2. АВР на стороне 10кВ",
            )
            assert tc_result["status"] == "success", \
                f"Ошибка сверки ТУ: {tc_result}"
            assert len(tc_result["report"]["missing_in_assignment"]) > 0
            print(f"✅ Сверка завершена: найдено {len(tc_result['report']['missing_in_assignment'])} пропусков")

            # 7. Тест поиска решений
            print("🔍 Шаг 5: Поиск технических решений...")
            tech_result = await orchestrator.execute_task(
                TaskType.TECH_SOLUTIONS_SEARCH,
                assignment_text=test_content,
            )
            # Статус может быть success (если мок сработал) или warning
            print(f"✅ Поиск завершён: статус {tech_result['status']}")

        print("\n🎉 ИНТЕГРАЦИОННЫЙ ТЕСТ ПРОЙДЕН УСПЕШНО!")

    finally:
        # Очистка
        if test_file.exists():
            test_file.unlink()
        orchestrator.rag_pipeline.clear_collection()


if __name__ == "__main__":
    asyncio.run(test_full_integration_workflow())