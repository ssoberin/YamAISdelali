import streamlit as st


def status_badge(status: str, message: str, icon: str = "") -> None:
    """
    Отображает статусный бейдж.
    
    Args:
        status: Тип статуса (success/error/warning/info/processing)
        message: Текст сообщения
        icon: Иконка (опционально)
    """
    styles = {
        "success": {
            "bg": "#d4edda",
            "color": "#155724",
            "border": "#c3e6cb",
        },
        "error": {
            "bg": "#f8d7da",
            "color": "#721c24",
            "border": "#f5c6cb",
        },
        "warning": {
            "bg": "#fff3cd",
            "color": "#856404",
            "border": "#ffeeba",
        },
        "info": {
            "bg": "#d1ecf1",
            "color": "#0c5460",
            "border": "#bee5eb",
        },
        "processing": {
            "bg": "#e2e3e5",
            "color": "#383d41",
            "border": "#d6d8db",
        },
    }
    
    style = styles.get(status, styles["info"])
    
    html = f"""
    <div style="
        background-color: {style['bg']};
        color: {style['color']};
        padding: 10px 15px;
        border-radius: 6px;
        border-left: 4px solid {style['border']};
        margin: 10px 0;
        font-weight: 600;
        display: flex;
        align-items: center;
        gap: 8px;
    ">
        {icon} {message}
    </div>
    """
    
    st.markdown(html, unsafe_allow_html=True)


def progress_step(step_name: str, status: str = "pending") -> None:
    """Отображает шаг прогресса с иконкой статуса."""
    icons = {
        "pending": "?",
        "processing": "??",
        "success": "?",
        "error": "?",
        "warning": "??",
    }
    
    icon = icons.get(status, "?")
    st.markdown(f"{icon} **{step_name}**")
