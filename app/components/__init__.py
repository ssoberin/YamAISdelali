"""
UI компоненты для Streamlit приложения.
"""
from .file_uploader import file_uploader, multi_file_uploader
from .status_badge import status_badge, progress_step
from .result_table import result_table, render_gost_table, render_comparison_table
from .document_viewer import (
    document_viewer,
    view_pdf,
    view_image,
    view_text,
    extracted_text_viewer,
)

__all__ = [
    "file_uploader",
    "multi_file_uploader",
    "status_badge",
    "progress_step",
    "result_table",
    "render_gost_table",
    "render_comparison_table",
    "document_viewer",
    "view_pdf",
    "view_image",
    "view_text",
    "extracted_text_viewer",
]