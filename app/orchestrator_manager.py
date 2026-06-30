"""
Менеджер оркестратора — создаёт и хранит оркестратор для всего приложения.
"""

import streamlit as st
from src.agent.orchestrator import AgentOrchestrator


def get_orchestrator() -> AgentOrchestrator:
    """
    Получает оркестратора из session_state.
    Если нет — создаёт и сохраняет.
    """
    if "orchestrator" not in st.session_state:
        st.session_state.orchestrator = AgentOrchestrator()
    
    return st.session_state.orchestrator


def clear_orchestrator():
    """Очищает оркестратора из session_state."""
    if "orchestrator" in st.session_state:
        del st.session_state.orchestrator