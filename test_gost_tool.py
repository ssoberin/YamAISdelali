"""Тест GOST Validator Tool."""

import asyncio
from src.mcp_tools.gost_validator_tool.tool import (
    validate_gost_references,
    check_specific_gost,
    get_replacement_gost,
)

async def test_gost_validator():
    print("🧪 Тест GOST Validator Tool...\n")
    
    # Тест 1: Проверка конкретного ГОСТа
    print("1️⃣ Проверка конкретного ГОСТа...")
    result = await check_specific_gost("ГОСТ Р 50571.5.52-2011")
    print(f"✅ Статус: {result['status']}")
    print(f"✅ ГОСТ: {result['reference']['number']}")
    print(f"✅ Статус: {result['reference']['status']}")
    print(f"✅ Замена: {result['reference'].get('replacement', 'нет')}\n")
    
    # Тест 2: Поиск замены
    print("2️⃣ Поиск замены устаревшего ГОСТа...")
    result = await get_replacement_gost("ГОСТ Р 50571.5.52-2011")
    print(f"✅ Старый ГОСТ: {result['old_gost']['number']}")
    if result['replacement']:
        print(f"✅ Замена: {result['replacement']['number']}")
    else:
        print("⚠️ Замена не найдена")
    print()
    
    # Тест 3: Валидация документа
    print("3️⃣ Валидация тестового документа...")
    
    test_text = """
    Задание на проектирование подстанции 110/10 кВ.
    
    При проектировании руководствоваться следующими нормативными документами:
    1. ГОСТ Р 50571.5.52-2011 — Электроустановки низковольтные
    2. СП 256.1325800.2016 — Электроустановки жилых и общественных зданий
    3. ПУЭ-7 — Правила устройства электроустановок
    4. СНиП 3.05.06-85 — Электротехнические устройства
    5. ГОСТ 24291-90 — Надёжность восстанавливаемых изделий
    
    Требования:
    - Установить два трансформатора мощностью 40 МВА
    - Предусмотреть АВР на стороне 10 кВ
    - Обеспечить заземление согласно ПУЭ
    """
    
    result = await validate_gost_references(
        document_text=test_text,
        document_name="Задание на проектирование ПС-110кВ",
    )
    
    print(f"✅ Статус: {result['status']}")
    
    if result["status"] == "success":
        report = result["report"]
        print(f"✅ Всего ссылок: {report['total_references']}")
        print(f"✅ Действующих: {report['active_count']}")
        print(f"✅ Заменённых: {report['replaced_count']}")
        print(f"✅ Отменённых: {report['cancelled_count']}")
        print(f"✅ Неизвестных: {report['unknown_count']}")
        print(f"✅ Есть устаревшие: {report['has_outdated']}")
        
        if report['recommendations']:
            print("\n📋 Рекомендации:")
            for rec in report['recommendations']:
                print(f"   {rec}")
    else:
        print(f" Ошибка: {result.get('error')}\n")

if __name__ == "__main__":
    asyncio.run(test_gost_validator())