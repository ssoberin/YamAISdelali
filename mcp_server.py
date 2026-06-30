"""
Главная точка входа для MCP сервера.

Объединяет все MCP tools из проекта в один сервер.
Позволяет внешним клиентам (Claude Desktop, IDE, кастомные UI) 
использовать все возможности агента через единый протокол.

Запуск:
    python mcp_server.py
    # или через CLI:
    mcp run mcp_server.py
"""

import sys
from pathlib import Path

# Добавляем корень проекта в PYTHONPATH, чтобы импорты работали
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcp.server.fastmcp import FastMCP

# Импортируем подсерверы из каждого tool
from src.mcp_tools.ocr_tool.tool import mcp as ocr_mcp
from src.mcp_tools.gost_validator_tool.tool import mcp as gost_mcp
from src.mcp_tools.tc_comparison_tool.tool import mcp as tc_mcp
from src.mcp_tools.tech_solutions_search_tool.tool import mcp as tech_search_mcp

# Создаём главный сервер
mcp = FastMCP(
    "LLM Agent MVP - Engineering Document Analyzer",
    instructions="""
    Ты — AI-ассистент для инженеров-проектировщиков.
    Используй доступные инструменты для анализа проектной документации,
    проверки ГОСТов, сверки ТУ и поиска технических решений.
    """
)

# Монтируем подсерверы в главный
# (FastMCP поддерживает метод include для объединения)
try:
    mcp.include(ocr_mcp)
    mcp.include(gost_mcp)
    mcp.include(tc_mcp)
    mcp.include(tech_search_mcp)
    print("✅ Все инструменты успешно зарегистрированы в MCP сервере.")
except Exception as e:
    print(f"⚠️ Ошибка при регистрации инструментов: {e}")
    print("Проверьте, что все зависимости установлены и LLM настроен.")

# Запуск сервера
if __name__ == "__main__":
    print("🚀 Запуск MCP сервера...")
    print("Сервер доступен для подключений.")
    mcp.run()