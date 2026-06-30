"""Тестирование Фазы 3: LLM Клиент и Промпты."""

from src.agent.llm_client import LLMClient
from src.agent.prompt_templates import Prompts

def test_prompts_rendering():
    """Проверяем, что промпты корректно рендерятся."""
    text = "Согласно ГОСТ Р 50571.5.52-2011 и СП 256.1325800.2016..."
    
    prompt = Prompts.GOST_EXTRACTION.format(text=text)
    assert "ГОСТ Р 50571.5.52-2011" in prompt
    assert "JSON-массива" in prompt
    print("✅ Рендеринг промптов работает")

def test_llm_client_init():
    """Проверяем инициализацию клиента."""
    try:
        client = LLMClient()
        print(f"✅ LLM клиент создан: {client.provider} / {client.model}")
        return client
    except Exception as e:
        print(f"⚠️ Не удалось создать клиент (проверь .env): {e}")
        return None

def test_llm_chat(client: LLMClient):
    """Тестовый запрос к LLM (если есть API ключ)."""
    if not client:
        print("⏭️ Пропуск теста чата (нет клиента)")
        return

    print("⏳ Отправляю тестовый запрос к LLM...")
    try:
        response = client.chat(
            messages=[{"role": "user", "content": "Назови 3 цвета радуги в формате JSON массива."}],
            system_prompt="Отвечай только JSON массивом строк."
        )
        print(f"✅ Ответ LLM: {response}")
    except Exception as e:
        print(f"❌ Ошибка LLM: {e}")

if __name__ == "__main__":
    print("🧪 Запуск тестов Фазы 3...\n")
    
    test_prompts_rendering()
    client = test_llm_client_init()
    test_llm_chat(client)
    
    print("\n Фаза 3 завершена.")