"""Тест оркестратора агента."""

import asyncio
from src.agent.orchestrator import AgentOrchestrator, TaskType

async def test_orchestrator():
    print(" Тест Agent Orchestrator...\n")
    
    # Инициализация
    orchestrator = AgentOrchestrator()
    
    # Тест 1: Статус системы
    print("1️⃣ Проверка статуса системы...")
    status = orchestrator.get_system_status()
    print(f"✅ LLM: {status['llm_provider']} / {status['llm_model']}")
    print(f"✅ RAG коллекция: {status['rag_collection']}")
    print(f"✅ Tools инициализированы: {status['tools_initialized']}\n")
    
    # Тест 2: Выполнение задачи GOST validation
    print("2️ Тест задачи GOST Validation...")
    
    test_text = """
    Задание на проектирование подстанции.
    
    При проектировании руководствоваться:
    1. ГОСТ Р 50571.5.52-2011 — Электроустановки низковольтные
    2. СП 256.1325800.2016 — Электроустановки жилых зданий
    3. ПУЭ-7 — Правила устройства электроустановок
    """
    
    result = await orchestrator.execute_task(
        TaskType.GOST_VALIDATION,
        document_text=test_text,
        document_name="Тестовое задание",
    )
    
    print(f"✅ Статус: {result['status']}")
    print(f"✅ Время выполнения: {result['execution_time_ms']} мс")
    
    if result["status"] == "success":
        report = result["report"]
        print(f"✅ Найдено ссылок: {report['total_references']}")
        print(f"✅ Действующих: {report['active_count']}")
        print(f"✅ Устаревших: {report['replaced_count'] + report['cancelled_count']}\n")
    
    # Тест 3: Полный workflow (упрощённый)
    print("3️⃣ Тест полного workflow...")
    
    assignment_text = """
    ЗАДАНИЕ НА ПРОЕКТИРОВАНИЕ
    
    1.1. Установить два трансформатора 40 МВА.
    1.2. Предусмотреть АВР на стороне 10 кВ.
    
    Нормативные документы:
    - ГОСТ Р 50571.5.52-2011
    - ПУЭ-7
    """
    
    tu_text = """
    ТЕХНИЧЕСКИЕ УСЛОВИЯ
    
    1. Категория надёжности: первая.
    2. Максимальная мощность: 80 МВА.
    3. Применить микропроцессорную защиту.
    """
    
    workflow_result = await orchestrator.run_full_workflow(
        assignment_text=assignment_text,
        tu_text=tu_text,
        assignment_name="Тестовое задание",
        tu_name="Тестовые ТУ",
    )
    
    print(f"✅ Workflow завершён")
    print(f"✅ Этапов выполнено: {workflow_result['stages_completed']}")
    print(f"✅ Общее время: {workflow_result['total_execution_time_ms']} мс")
    print(f"✅ Этапы: {list(workflow_result['stages'].keys())}\n")
    
    # Проверяем результаты каждого этапа
    for stage_name, stage_result in workflow_result["stages"].items():
        if isinstance(stage_result, dict):
            print(f"   {stage_name}: {stage_result.get('status', 'unknown')}")
        elif isinstance(stage_result, list):
            print(f"   {stage_name}: {len(stage_result)} результатов")
    
    print("\n🎉 Тест оркестратора завершён!")

if __name__ == "__main__":
    asyncio.run(test_orchestrator())