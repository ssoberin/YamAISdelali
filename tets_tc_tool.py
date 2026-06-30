"""Тест TC Comparison Tool."""

import asyncio
from src.mcp_tools.tc_comparison_tool.tool import compare_assignment_with_tu

async def test_tc_comparison():
    print("️ Тест TC Comparison Tool...\n")
    
    assignment_text = """
    ЗАДАНИЕ НА ПРОЕКТИРОВАНИЕ ПОДСТАНЦИИ 110/10 кВ
    
    1.1. Установить два силовых трансформатора мощностью 40 МВА каждый.
    1.2. Предусмотреть автоматическое включение резерва (АВР) на стороне 10 кВ.
    1.3. Обеспечить заземление согласно ПУЭ-7.
    1.4. Категория надёжности электроснабжения: вторая.
    """
    
    tu_text = """
    ТЕХНИЧЕСКИЕ УСЛОВИЯ
    
    1. Точка подключения: ПС-110 кВ "Центральная".
    2. Категория надёжности: первая (требование резервирования от двух независимых источников).
    3. Максимальная заявленная мощность: 80 МВА.
    4. Обязательное применение микропроцессорной релейной защиты с функцией АЧР.
    5. Предусмотреть систему пожаротушения трансформаторов (водяное орошение).
    """
    
    print("📄 Документы:")
    print(f"   Задание: {len(assignment_text)} символов")
    print(f"   ТУ: {len(tu_text)} символов\n")
    
    print(" Запуск сверки...")
    
    result = await compare_assignment_with_tu(
        assignment_text=assignment_text,
        tu_text=tu_text,
        assignment_name="Задание ПС-110кВ",
        tu_name="ТУ на подключение",
    )
    
    print(f"\n✅ Статус: {result['status']}")
    
    if result["status"] == "success" and result.get("report"):
        report = result["report"]
        print(f"📊 Статистика:")
        print(f"   Требований в ТУ: {report['total_tu_requirements']}")
        print(f"   Совпало: {report['matched_count']}")
        print(f"   Пропущено в Задании: {len(report['missing_in_assignment'])}")
        print(f"   Конфликтов: {len(report['conflicts'])}")
        
        if report['missing_in_assignment']:
            print("\n⚠️ Пропущенные требования:")
            for item in report['missing_in_assignment']:
                print(f"   - [{item['tu_requirement']['id']}] {item['tu_requirement']['text']}")
                print(f"     Причина: {item['reason']}")
        
        if report['conflicts']:
            print("\n Конфликты:")
            for item in report['conflicts']:
                print(f"   - ТУ [{item['tu_requirement']['id']}]: {item['tu_requirement']['text']}")
                print(f"     Задание [{item['assignment_requirement']['id']}]: {item['assignment_requirement']['text']}")
                print(f"     Описание: {item['description']}")
    else:
        print(f"⚠️ Результат: {result.get('message', 'Неизвестная ошибка')}")

if __name__ == "__main__":
    asyncio.run(test_tc_comparison())