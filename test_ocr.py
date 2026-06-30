"""Тест OCR Tool."""

import asyncio
from pathlib import Path
from src.mcp_tools.ocr_tool.tool import extract_text_from_scanned_document

async def test_ocr():
    print("🧪 Тест OCR Tool...\n")
    
    # Создаём тестовый PDF (заглушка — в реальности нужен настоящий скан)
    # Для теста используем обычный PDF с текстом
    test_pdf = Path("test_ocr.pdf")
    
    if not test_pdf.exists():
        print("⚠️ Тестовый PDF не найден. Создайте файл test_ocr.pdf")
        print("   Или используйте любой PDF со сканом текста.\n")
        return
    
    # Вызываем tool
    result = await extract_text_from_scanned_document(
        file_path=str(test_pdf),
        language="rus,eng",
        ocr_engine="tesseract",
    )
    
    print(f"✅ Статус: {result['status']}")
    
    if result["status"] == "success":
        ocr_result = result["result"]
        print(f"✅ Страниц: {ocr_result['total_pages']}")
        print(f"✅ Уверенность: {ocr_result['average_confidence']:.2f}")
        print(f"✅ Текст (первые 200 символов): {ocr_result['full_text'][:200]}...\n")
    else:
        print(f" Ошибка: {result.get('error')}\n")

if __name__ == "__main__":
    asyncio.run(test_ocr())